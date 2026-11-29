#include "MishiAnimInstance.h"
#include "MishiUE.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"

// mishi.SpringColliders 1: the bone cloth's colliders drawn over the body (green wire spheres, a capsule as its two ends and
// its axis) - to see that a fitted buttock or thigh stands where the skin is (a shot's "cmd" can set it)
// 2: the colliders and the cloth's own particles and bones, on top of everything (through the body and the dress): where the
// cloth stands against what it lies on.  Neither shows in a shot with "hold": a held scene draws no new frame of them.
static TAutoConsoleVariable<int32> CVarMishiSpringColliders(TEXT("mishi.SpringColliders"), 0,
	TEXT("1: draw the bone cloth's colliders; 2: them and the cloth's particles, on top of everything"));
// mishi.SpringDump <a number it did not have>: the cloth's state goes to the log once (FMishiSprings::Describe)
static TAutoConsoleVariable<int32> CVarMishiSpringDump(TEXT("mishi.SpringDump"), 0, TEXT("a number it did not have: the bone cloth's state to the log, once"));

namespace
{
	FAnimExtractContext Extract(const FMishiClipSlot& Slot)
	{
		return FAnimExtractContext(double(Slot.Time), false, FDeltaTimeRecord(), Slot.bLoop);
	}
}

bool FMishiAnimProxy::Evaluate(FPoseContext& Output)
{
	UAnimSequence* A = Now.Seq;
	UAnimSequence* B = Prev.Seq;
	if (!A)
	{
		Output.ResetToRefPose();
		return true;
	}
	if (!B || Alpha >= 1.f)
	{
		FAnimationPoseData Data(Output);
		A->GetAnimationPose(Data, Extract(Now));
	}
	else
	{
		FPoseContext PoseA(Output);
		FPoseContext PoseB(Output);
		FAnimationPoseData DataA(PoseA);
		FAnimationPoseData DataB(PoseB);
		A->GetAnimationPose(DataA, Extract(Now));
		B->GetAnimationPose(DataB, Extract(Prev));
		FAnimationPoseData Out(Output);
		FAnimationRuntime::BlendTwoPosesTogether(DataA, DataB, Alpha, Out);
	}
	// the clips' pose is what the bone cloth hangs on and is pulled to
	if (Springs.IsConfigured())
	{
		if (bSpringsOn)
			Springs.Apply(Output.Pose, GetRequiredBones(), GetComponentTransform(), GetActorTransform(), GetDeltaSeconds(), FloorZ);
		else
			Springs.Reset();
#if ENABLE_ANIM_DRAW_DEBUG
		const int32 Draw = CVarMishiSpringColliders.GetValueOnAnyThread();
		if (bSpringsOn && Draw > 0)
		{
			const ESceneDepthPriorityGroup Depth = Draw > 1 ? SDPG_Foreground : SDPG_World;
			TArray<FMishiSprings::FColliderShape> Shapes;
			Springs.ColliderShapes(Shapes);
			for (const FMishiSprings::FColliderShape& Shape : Shapes)
			{
				AnimDrawDebugSphere(Shape.A, Shape.RA, 16, FColor::Green, false, -1.f, 0.f, Depth);
				if (!Shape.bSphere)
				{
					AnimDrawDebugSphere(Shape.B, Shape.RB, 16, FColor::Green, false, -1.f, 0.f, Depth);
					AnimDrawDebugLine(Shape.A, Shape.B, FColor::Green, false, -1.f, 0.f, Depth);
				}
			}
			if (Draw > 1)
			{
				static const FColor Colors[] = {FColor::Yellow, FColor::Cyan, FColor::Magenta, FColor::Orange, FColor::White, FColor::Blue};
				TArray<FMishiSprings::FChainShape> Cloth;
				Springs.ChainShapes(Cloth);
				for (int32 K = 0; K < Cloth.Num(); ++K)
					for (int32 I = 1; I < Cloth[K].Points.Num(); ++I)
					{
						AnimDrawDebugSphere(Cloth[K].Points[I], Cloth[K].Radius, 8, Colors[K % UE_ARRAY_COUNT(Colors)], false, -1.f, 0.f, Depth);
						AnimDrawDebugLine(Cloth[K].Points[I - 1], Cloth[K].Points[I], Colors[K % UE_ARRAY_COUNT(Colors)], false, -1.f, 0.5f, Depth);
					}
			}
		}
#endif
		static int32 LastDump = 0;          // (one body has cloth)
		const int32 Dump = CVarMishiSpringDump.GetValueOnAnyThread();
		if (bSpringsOn && Dump != LastDump)
		{
			LastDump = Dump;
			UE_LOG(LogMishi, Log, TEXT("springs %d:\n%s"), Dump, *Springs.Describe());
		}
	}
	return true;
}

FAnimInstanceProxy* UMishiAnimInstance::CreateAnimInstanceProxy()
{
	return new FMishiAnimProxy(this);
}

void UMishiAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete static_cast<FMishiAnimProxy*>(InProxy);
}

void UMishiAnimInstance::PreUpdateAnimation(float DeltaSeconds)
{
	Super::PreUpdateAnimation(DeltaSeconds);
	FMishiAnimProxy& Proxy = GetProxyOnGameThread<FMishiAnimProxy>();
	Proxy.Now = Now;
	Proxy.Prev = Prev;
	Proxy.Alpha = Alpha;
	if (bSpringsDirty)
	{
		Proxy.Springs.Configure(SpringSetup);
		bSpringsDirty = false;
	}
	if (bSpringsReset)
	{
		Proxy.Springs.Reset();
		bSpringsReset = false;
	}
	Proxy.bSpringsOn = bSpringsOn;
	Proxy.FloorZ = FloorZ;
}

void UMishiAnimInstance::Play(UAnimSequence* Seq, bool bLoop, float BlendSeconds)
{
	if (Now.Seq && BlendSeconds > 0.f)
	{
		Prev = Now;
		Alpha = 0.f;
	}
	else
	{
		Prev = FMishiClipSlot();
		Alpha = 1.f;
	}
	Now.Seq = Seq;
	Now.Time = 0.f;
	Now.bLoop = bLoop;
	BlendTime = FMath::Max(BlendSeconds, 0.f);
}

void UMishiAnimInstance::Step(FMishiClipSlot& Slot, float DeltaSeconds)
{
	if (!Slot.Seq)
		return;
	const float Length = FMath::Max(Slot.Seq->GetPlayLength(), 1e-3f);
	Slot.Time += DeltaSeconds;
	if (Slot.bLoop)
		Slot.Time = FMath::Fmod(Slot.Time, Length);
	else
		Slot.Time = FMath::Min(Slot.Time, Length);
}

void UMishiAnimInstance::Advance(float DeltaSeconds)
{
	Step(Now, DeltaSeconds);
	if (Prev.Seq)
	{
		Step(Prev, DeltaSeconds);
		Alpha = BlendTime > 0.f ? FMath::Min(1.f, Alpha + DeltaSeconds / BlendTime) : 1.f;
		if (Alpha >= 1.f)
			Prev = FMishiClipSlot();
	}
}
