// The front page of the packaged game (user 11-29: "make it an exe, with a page to pick a character like the game's; after the
// pick, go to her eros room or show her battle"): pick a character, then one of her battle showcases or one of her rooms.
// The level /Game/Mishi/Maps/Menu holds an AMishiMenuInfo - the list (Tools/make_menu.py) and its pictures, put there by
// Tools/import_menu.py - and runs AMishiMenuGameMode.  Esc in a scene comes back here.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "MishiMenu.generated.h"

class SMishiMenu;
class UTexture2D;

/** What the menu offers: MenuJson = {"title", "characters": [{"name", "image", "battles": [{"label", "map", "image"}], "rooms": [...]}]},
    an "image" being an index into Images. */
UCLASS()
class MISHIUE_API AMishiMenuInfo : public AActor
{
	GENERATED_BODY()

public:
	AMishiMenuInfo();

	UPROPERTY(EditAnywhere, Category = "Mishi")
	FString MenuJson;

	UPROPERTY(EditAnywhere, Category = "Mishi")
	TArray<TObjectPtr<UTexture2D>> Images;
};

UCLASS()
class MISHIUE_API AMishiMenuGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AMishiMenuGameMode();
};

UCLASS()
class MISHIUE_API AMishiMenuController : public APlayerController
{
	GENERATED_BODY()

public:
	AMishiMenuController();

	/** Opens a level by its package name (/Game/Mishi/Maps/a08_s01); the character page it was picked on is remembered. */
	void Go(const FString& Map, int32 CharacterIndex);
	void Quit();

	/** The menu's level: a scene's Esc comes back to it, when the build has it. */
	static const TCHAR* MenuMap;
	static bool HasMenu();
	/** Back to the menu from a scene (nothing when there is no menu level). */
	static void OpenMenu(UObject* WorldContext);
	/** The character whose page the menu showed last (it opens on it again). */
	static int32 LastCharacter;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void PlayerTick(float DeltaTime) override;

private:
	TSharedPtr<SMishiMenu> Menu;
};

/** -MishiMenuTest: a trip through the menu that takes pictures (<project>/Saved/MishiMenuTest/*.png): the list, a character's
    page, her first battle, the list again, her first room; then the game quits.  The step survives the levels it opens. */
struct MISHIUE_API FMishiMenuTest
{
	static bool On();
	static void TickMenu(AMishiMenuController* PC, SMishiMenu* Menu, float DeltaTime);
	static void TickScene(APlayerController* PC, float DeltaTime);

private:
	static int32 Step;
	static float Timer;
	static bool bShot;
	static FString NextMap;
	static void Shot(const FString& Name);
};
