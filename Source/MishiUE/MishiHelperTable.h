// Mishi: how a body's helper bones go with its joints, learnt from that body's own clips (user 12-12: "审音者，衣服隐藏后，
// 胳膊还是有细微差别，再看看哪里不对").
#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "MishiHelperTable.generated.h"

/** One helper bone and the joint that moves it: its place on its parent at a number of that joint's turns. */
USTRUCT(BlueprintType)
struct FMishiHelperDriven
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Mishi")
	FName Bone;

	/** The joint whose turn moves it: a sister bone (the forearm for an elbow's muscle) or its parent. */
	UPROPERTY(EditAnywhere, Category = "Mishi")
	FName Driver;

	/** 11 numbers a sample, in this body's own bone space: the driver's turn on its parent (x y z w), the helper's place on
	 *  its parent (x y z, cm) and its turn there (x y z w). */
	UPROPERTY(EditAnywhere, Category = "Mishi")
	TArray<float> Samples;

	/** How much of a sister joint's turn the helper takes in the clips (1: all of it, 0.46 the elbow's muscle; 0: its parent
	 *  drives it): past the samples it goes on turning so (a06's elbow bends to 135 degrees, the nude body's clips to 85). */
	UPROPERTY(EditAnywhere, Category = "Mishi")
	float Ratio = 0.f;
};

/**
 * <a body's mesh>_helpers (Tools/helper_table.py, from the body's own clips): the game's rigs move helper bones with the
 * joints - the nude body's elbow muscle (Muscle Strand040) turns half the elbow's bend and slides 6 cm round it, the knee's
 * and the ankle's helpers go with the calf and the foot.  Another body's clips have no such bones (a06 has none of them):
 * worn on her (UMishiDress) they are put where this body's own clips had them at her joint's turn.
 */
UCLASS(BlueprintType)
class MISHIUE_API UMishiHelperTable : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, Category = "Mishi")
	TArray<FMishiHelperDriven> Helpers;
};
