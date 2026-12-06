#include "MishiDress.h"

#include "Engine/SkeletalMesh.h"
#include "Components/SkeletalMeshComponent.h"

UMishiDress::UMishiDress()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;     // after her clips and bone cloth are worked out
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void UMishiDress::Wear(USkeletalMesh* Mesh, USkeletalMeshComponent* InLeader)
{
	if (Leader.IsValid())
		RemoveTickPrerequisiteComponent(Leader.Get());
	Leader = InLeader;
	LeaderIndex.Reset();
	SetSkinnedAssetAndUpdate(Mesh);
	if (!Mesh || !InLeader)
	{
		SetVisibility(false);
		SetComponentTickEnabled(false);
		return;
	}
	AddTickPrerequisiteComponent(InLeader);
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	LeaderIndex.SetNumUninitialized(Ref.GetNum());
	for (int32 I = 0; I < Ref.GetNum(); ++I)
		LeaderIndex[I] = InLeader->GetBoneIndex(Ref.GetBoneName(I));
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
	if (!L || !Mesh || LeaderIndex.Num() != BoneSpaceTransforms.Num())
		return;
	const TArray<FTransform>& Hers = L->GetComponentSpaceTransforms();
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	const TArray<FTransform>& RefLocal = Ref.GetRefBonePose();
	Component.SetNumUninitialized(LeaderIndex.Num());
	// (the bones come parents first)
	for (int32 I = 0; I < LeaderIndex.Num(); ++I)
	{
		const int32 Parent = Ref.GetParentIndex(I);
		const int32 H = LeaderIndex[I];
		if (Hers.IsValidIndex(H))
		{
			Component[I] = Hers[H];
			BoneSpaceTransforms[I] = Parent >= 0 ? Component[I].GetRelativeTransform(Component[Parent]) : Component[I];
		}
		else
		{
			// not hers: where the outfit has it under its parent
			BoneSpaceTransforms[I] = RefLocal[I];
			Component[I] = Parent >= 0 ? RefLocal[I] * Component[Parent] : RefLocal[I];
		}
	}
	MarkRefreshTransformDirty();
}
