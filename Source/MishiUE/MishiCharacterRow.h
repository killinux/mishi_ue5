#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "MishiCharacterRow.generated.h"

/** One source entry in an editor catalog. The full source ID is the row key, including any FM suffix. */
USTRUCT(BlueprintType)
struct MISHIUE_API FMishiCharacterRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mishi")
	FString CharacterName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mishi")
	FString SuitName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mishi")
	FString Outfit;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mishi")
	FString Scene;

	/** Existing slices and maps, recorded separately so a partial import stays visible. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mishi")
	TArray<FString> Slices;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mishi")
	TArray<FString> Maps;
};
