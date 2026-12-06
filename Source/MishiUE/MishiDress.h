// Another outfit of hers (user 12-06: "能选衣服，换衣服"): a body that takes her moving one's pose bone by bone.
// Not the engine's leader pose: that leaves a bone hers does not have (a08's calf twist bones on a06) where the outfit's bind pose
// put it in the component's space - the skin round the ankle stayed behind and stretched ("脚踝有问题").  Here such a bone goes
// with the bone it lies along in the bind pose (UMishiDress::Wear), as the outfit was made: it goes with the leg.
#pragma once

#include "CoreMinimal.h"
#include "Components/PoseableMeshComponent.h"
#include "MishiDress.generated.h"

UCLASS()
class MISHIUE_API UMishiDress : public UPoseableMeshComponent
{
	GENERATED_BODY()

public:
	UMishiDress();

	/** Put this body on and follow Leader (nullptr: none, out of the picture). */
	void Wear(USkeletalMesh* Mesh, USkeletalMeshComponent* Leader);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void Follow();

	TWeakObjectPtr<USkeletalMeshComponent> Leader;
	TArray<int32> LeaderIndex;            // per bone of this body: the leader's bone of the same name (INDEX_NONE: none)
	TArray<FTransform> Component;         // this body's pose, component space (scratch)
	// per bone of this body: what turns the leader's bone, in its own bind pose, into this body's in its bind pose.  The two
	// were bound apart - a08's feet are bound on tiptoe for its heels, a06's are not: her turn of the foot copied as it is
	// twisted a08's ankle ("脚脖子还是不对"); her turn away from her bind pose put on a08's own bind pose is the same motion.
	TArray<FQuat> BindTurn;
	// per bone she has not: the bone of this body it goes with (INDEX_NONE: none, the root) and where it is from that one
	TArray<int32> Driver, Driver2;         // (Driver2: a helper at a joint goes halfway between the two)
	TArray<FTransform> FromDriver, FromDriver2;
};
