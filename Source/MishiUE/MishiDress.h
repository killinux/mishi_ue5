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

	/** Which helpers go by this body's own rig (<mesh>_helpers): 1 those she has not (default), 2 also those of hers a sister
	 *  joint drives here, 0 none (the rules of Wear alone) - the console's MishiDressHelpers, to compare. */
	static int32 HelperMode;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void Follow();

	TWeakObjectPtr<USkeletalMeshComponent> Leader;
	TArray<int32> LeaderIndex;            // per bone of this body: the leader's bone of the same name (INDEX_NONE: none)
	TArray<FTransform> Component;         // this body's pose, component space (scratch)
	// per bone of this body: its bone axes against hers (SnapToAxes: traded axes only, never a pose's few degrees)
	TArray<FQuat> BindTurn;
	// per bone she has not: the bone of this body it goes with (INDEX_NONE: none, the root) and where it is from that one
	TArray<int32> Driver, Driver2;         // (Driver2: a helper at a joint goes halfway between the two)
	TArray<FTransform> FromDriver, FromDriver2;
	TArray<bool> bFk;                     // per bone of hers: her turn, its own length under its parent (see Wear)
	// per bone of hers that is not of the body's skeleton (a helper, a twist bone, a strand of hair): it keeps where it is on
	// its parent in THIS body and takes only how hers moves on hers (see Follow); HerOnParent = hers on her parent, bound
	TArray<bool> bHelper;
	TArray<FTransform> HerOnParent;
	// per bone she has not that this body's own clips move with one of its joints (<mesh>_helpers, Tools/helper_table.py):
	// that joint (INDEX_NONE: none - the rules of Wear) and its samples (11 floats each, see UMishiHelperTable)
	TArray<int32> HelperDriver;
	TArray<int32> HelperSamplesIndex;
	TArray<TArray<float>> HelperSamples;
	TArray<float> HelperRatio;                       // (past the samples: this part of the sister joint's further turn)
	TArray<bool> bHelperOverHers;                    // (a bone of hers this body's own rig moves otherwise: HelperMode 2)
	TArray<int32> Order;                             // every bone after its parent and the bones it goes with
};
