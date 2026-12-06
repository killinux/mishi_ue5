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
	// A bone she has not goes with the bone it twists along, of its parent and its parent's other children of hers.  Its
	// parent is not always that one: Biped hangs the calf twist under the THIGH (a08), and under the thigh the twist stayed
	// straight while the knee bent - a08's greaves are skinned to it ("脚脖子还是不对").  Nor does the bind pose tell them
	// apart: the legs are straight there, thigh and calf lie alike (12-06: the first try by angle kept the calf twist on the
	// thigh).  So: by name first (LCalfTwist -> L Calf, ThighTwist_LT -> L Thigh, ArmTwist_L -> L UpperArm); a helper at a
	// joint with no name of its own (knee_L) halfway between the two bones; anything else with its parent.
	auto Part = [](const FString& BoneName)          // "Bip001-L-Calf" -> "calf"
	{
		FString S = BoneName;
		int32 Dash;
		if (S.FindLastChar(TEXT('-'), Dash))
			S = S.Mid(Dash + 1);
		return S.ToLower();
	};
	auto Stem = [](const FString& BoneName)          // "Bip001-LCalfTwist1" -> "lcalf", "Bip001-ArmTwist_L" -> "arm"
	{
		FString S = BoneName;
		int32 Dash;
		if (S.FindLastChar(TEXT('-'), Dash))
			S = S.Mid(Dash + 1);
		S = S.ToLower();
		const int32 Twist = S.Find(TEXT("twist"));
		return Twist > 0 ? S.Left(Twist) : FString();
	};
	Driver.SetNumUninitialized(Num);
	Driver2.SetNumUninitialized(Num);
	FromDriver.SetNumUninitialized(Num);
	FromDriver2.SetNumUninitialized(Num);
	for (int32 I = 0; I < Num; ++I)
	{
		Driver[I] = Driver2[I] = INDEX_NONE;
		FromDriver[I] = FromDriver2[I] = Ref.GetRefBonePose()[I];
		const int32 P = Ref.GetParentIndex(I);
		if (LeaderIndex[I] != INDEX_NONE || P < 0)
			continue;
		Driver[I] = P;
		FromDriver[I] = Ref.GetRefBonePose()[I];
		if (LeaderIndex[P] == INDEX_NONE)
			continue;                                     // (under a bone she has not either: with it, as made)
		TArray<int32> Kids;
		for (int32 K = 0; K < Num; ++K)
			if (K != I && Ref.GetParentIndex(K) == P && LeaderIndex[K] != INDEX_NONE)
				Kids.Add(K);
		const FString Name = Ref.GetBoneName(I).ToString().ToLower(), MyStem = Stem(Ref.GetBoneName(I).ToString());
		int32 Best = INDEX_NONE;
		const FString ParentPart = Part(Ref.GetBoneName(P).ToString());
		if (Name.Contains(ParentPart) || (!MyStem.IsEmpty() && ParentPart.Contains(MyStem.Right(FMath::Min(MyStem.Len(), 3)))))
			Best = P;
		for (int32 K : Kids)
			if (Best == INDEX_NONE && Name.Contains(Part(Ref.GetBoneName(K).ToString())))
				Best = K;
		if (Best == INDEX_NONE)
			for (int32 K : Kids)
				if (Best == INDEX_NONE && FVector::Dist(Mine[I].GetLocation(), Mine[K].GetLocation()) < 4.0)
				{
					// at the joint: halfway between the bone above and the one below
					Best = P;
					Driver2[I] = K;
					FromDriver2[I] = Mine[I].GetRelativeTransform(Mine[K]);
				}
		if (Best == INDEX_NONE)
			Best = P;          // (not by the bind pose's angles: they put the breasts on the neck, 12-06)
		Driver[I] = Best;
		FromDriver[I] = Mine[I].GetRelativeTransform(Mine[Best]);
	}
	// (what differs from her: in the log once per outfit put on)
	for (int32 I = 0; I < Num; ++I)
	{
		const FString Name = Ref.GetBoneName(I).ToString();
		if (LeaderIndex[I] != INDEX_NONE)
		{
			const FVector D = Mine[I].GetLocation() - Hers[LeaderIndex[I]].GetLocation();
			const double Deg = FMath::RadiansToDegrees(BindTurn[I].GetAngle());
			if (Deg > 3.0 || D.Size() > 0.5)
				UE_LOG(LogTemp, Log, TEXT("MishiDress %s: bind differs %.1f deg, %.2f cm (%.2f %.2f %.2f)"), *Name, Deg, D.Size(), D.X, D.Y, D.Z);
		}
		else if (Driver[I] >= 0)
			UE_LOG(LogTemp, Log, TEXT("MishiDress %s: not hers, goes with %s%s%s"), *Name, *Ref.GetBoneName(Driver[I]).ToString(),
				Driver2[I] >= 0 ? TEXT(" and ") : TEXT(""), Driver2[I] >= 0 ? *Ref.GetBoneName(Driver2[I]).ToString() : TEXT(""));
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
	// her bones first, as hers are.  (Not "her turn away from her bind pose, on this body's bind pose": the two are bound in
	// other poses - the nude body's arms 17 degrees from a06's - while the joints still come where hers are, so the limb
	// turned off the line of its own bones: a crease in the bent elbow, 12-06 "右胳膊肘弯曲的地方，有一点点不对".)
	for (int32 I = 0; I < Num; ++I)
		if (Hers.IsValidIndex(LeaderIndex[I]))
			Component[I] = Hers[LeaderIndex[I]];
	// ... then the others, each with the bone it goes with (parents come first: a driver that is not hers is done by then)
	for (int32 I = 0; I < Num; ++I)
		if (!Hers.IsValidIndex(LeaderIndex[I]))
		{
			Component[I] = Driver[I] >= 0 ? FromDriver[I] * Component[Driver[I]] : FromDriver[I];
			if (Driver2[I] >= 0)
			{
				const FTransform Other = FromDriver2[I] * Component[Driver2[I]];
				Component[I].SetRotation(FQuat::Slerp(Component[I].GetRotation(), Other.GetRotation(), 0.5f).GetNormalized());
				Component[I].SetTranslation(FMath::Lerp(Component[I].GetTranslation(), Other.GetTranslation(), 0.5));
			}
		}
	for (int32 I = 0; I < Num; ++I)
	{
		const int32 Parent = Ref.GetParentIndex(I);
		BoneSpaceTransforms[I] = Parent >= 0 ? Component[I].GetRelativeTransform(Component[Parent]) : Component[I];
	}
	MarkRefreshTransformDirty();
}
