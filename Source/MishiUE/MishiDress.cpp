#include "MishiDress.h"

#include "Engine/SkeletalMesh.h"
#include "Components/SkeletalMeshComponent.h"

UMishiDress::UMishiDress()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;     // after her clips and bone cloth are worked out
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

static TArray<FTransform> BindPose(const FReferenceSkeleton& R)
{
	TArray<FTransform> Out;
	Out.SetNumUninitialized(R.GetNum());
	for (int32 I = 0; I < R.GetNum(); ++I)
	{
		const int32 P = R.GetParentIndex(I);
		Out[I] = P >= 0 ? R.GetRefBonePose()[I] * Out[P] : R.GetRefBonePose()[I];
	}
	return Out;
}

void UMishiDress::Wear(USkeletalMesh* Mesh, USkeletalMeshComponent* InLeader)
{
	if (Leader.IsValid())
		RemoveTickPrerequisiteComponent(Leader.Get());
	Leader = InLeader;
	LeaderIndex.Reset();
	Driver.Reset();
	FromDriver.Reset();
	SetSkinnedAssetAndUpdate(Mesh);
	if (!Mesh || !InLeader)
	{
		SetVisibility(false);
		SetComponentTickEnabled(false);
		return;
	}
	AddTickPrerequisiteComponent(InLeader);
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	const int32 Num = Ref.GetNum();
	LeaderIndex.SetNumUninitialized(Num);
	for (int32 I = 0; I < Num; ++I)
		LeaderIndex[I] = InLeader->GetBoneIndex(Ref.GetBoneName(I));
	const TArray<FTransform> Mine = BindPose(Ref);
	const USkeletalMesh* HerMesh = Cast<USkeletalMesh>(InLeader->GetSkinnedAsset());
	const TArray<FTransform> Hers = HerMesh ? BindPose(HerMesh->GetRefSkeleton()) : TArray<FTransform>();
	BindTurn.SetNumUninitialized(Num);
	for (int32 I = 0; I < Num; ++I)
		BindTurn[I] = Hers.IsValidIndex(LeaderIndex[I])
			? (Hers[LeaderIndex[I]].GetRotation().Inverse() * Mine[I].GetRotation()).GetNormalized() : FQuat::Identity;
	// A bone she has not goes with the bone it twists along: of its parent and its parent's other children, the one it lies
	// along in the bind pose.  Its parent is not always that one - Biped hangs the calf twist under the THIGH (a08), and
	// under the thigh the twist stayed straight while the knee bent: a08's greaves are skinned to it ("脚脖子还是不对").
	Driver.SetNumUninitialized(Num);
	FromDriver.SetNumUninitialized(Num);
	for (int32 I = 0; I < Num; ++I)
	{
		Driver[I] = INDEX_NONE;
		FromDriver[I] = Ref.GetRefBonePose()[I];
		const int32 P = Ref.GetParentIndex(I);
		if (LeaderIndex[I] != INDEX_NONE || P < 0)
			continue;
		int32 Best = P;
		if (LeaderIndex[P] != INDEX_NONE)
		{
			double BestAngle = Mine[I].GetRotation().AngularDistance(Mine[P].GetRotation());
			for (int32 K = 0; K < Num; ++K)
				if (K != I && Ref.GetParentIndex(K) == P && LeaderIndex[K] != INDEX_NONE)
				{
					const double A = Mine[I].GetRotation().AngularDistance(Mine[K].GetRotation());
					if (A < BestAngle - 0.05)
					{
						BestAngle = A;
						Best = K;
					}
				}
		}
		Driver[I] = Best;
		FromDriver[I] = Mine[I].GetRelativeTransform(Mine[Best]);
	}
	SetComponentTickEnabled(true);
	Follow();
	SetVisibility(true);
}

void UMishiDress::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Follow();
}

void UMishiDress::Follow()
{
	const USkeletalMeshComponent* L = Leader.Get();
	const USkeletalMesh* Mesh = Cast<USkeletalMesh>(GetSkinnedAsset());
	const int32 Num = LeaderIndex.Num();
	if (!L || !Mesh || Num != BoneSpaceTransforms.Num() || Driver.Num() != Num)
		return;
	const TArray<FTransform>& Hers = L->GetComponentSpaceTransforms();
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	Component.SetNumUninitialized(Num);
	// her bones first (her bone where it is, turned as far from her bind pose as hers is, from this body's bind pose) ...
	for (int32 I = 0; I < Num; ++I)
	{
		const int32 H = LeaderIndex[I];
		if (!Hers.IsValidIndex(H))
			continue;
		Component[I] = Hers[H];
		Component[I].SetRotation((Hers[H].GetRotation() * BindTurn[I]).GetNormalized());
	}
	// ... then the others, each with the bone it goes with (parents come first: a driver that is not hers is done by then)
	for (int32 I = 0; I < Num; ++I)
		if (!Hers.IsValidIndex(LeaderIndex[I]))
			Component[I] = Driver[I] >= 0 ? FromDriver[I] * Component[Driver[I]] : FromDriver[I];
	for (int32 I = 0; I < Num; ++I)
	{
		const int32 Parent = Ref.GetParentIndex(I);
		BoneSpaceTransforms[I] = Parent >= 0 ? Component[I].GetRelativeTransform(Component[Parent]) : Component[I];
	}
	MarkRefreshTransformDirty();
}
