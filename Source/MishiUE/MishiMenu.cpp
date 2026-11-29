#include "MishiMenu.h"
#include "MishiUE.h"
#include "SMishiMenu.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

const TCHAR* AMishiMenuController::MenuMap = TEXT("/Game/Mishi/Maps/Menu");
int32 AMishiMenuController::LastCharacter = INDEX_NONE;

AMishiMenuInfo::AMishiMenuInfo()
{
	PrimaryActorTick.bCanEverTick = false;
}

AMishiMenuGameMode::AMishiMenuGameMode()
{
	DefaultPawnClass = nullptr;                          // nothing to walk: the page covers the window
	PlayerControllerClass = AMishiMenuController::StaticClass();
}

AMishiMenuController::AMishiMenuController()
{
	bShowMouseCursor = true;
	bEnableClickEvents = false;
	bEnableMouseOverEvents = false;
}

bool AMishiMenuController::HasMenu()
{
	static int32 Known = -1;
	if (Known < 0)
		Known = FPackageName::DoesPackageExist(MenuMap) ? 1 : 0;
	return Known == 1;
}

void AMishiMenuController::OpenMenu(UObject* WorldContext)
{
	if (HasMenu() && WorldContext)
		UGameplayStatics::OpenLevel(WorldContext, FName(MenuMap));
}

void AMishiMenuController::BeginPlay()
{
	Super::BeginPlay();
	if (!IsLocalController())
		return;
	FInputModeGameAndUI Mode;
	Mode.SetHideCursorDuringCapture(false);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	SetInputMode(Mode);
	AMishiMenuInfo* Info = nullptr;
	for (TActorIterator<AMishiMenuInfo> It(GetWorld()); It; ++It)
	{
		Info = *It;
		break;
	}
	if (!Info)
		UE_LOG(LogMishi, Error, TEXT("menu: no AMishiMenuInfo in the level (Tools/import_menu.py)"));
	if (UGameViewportClient* Viewport = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
	{
		Menu = SNew(SMishiMenu).Owner(this).Info(Info);
		Viewport->AddViewportWidgetContent(Menu.ToSharedRef(), 10);
		if (LastCharacter != INDEX_NONE && LastCharacter < Menu->NumCharacters())
			Menu->ShowCharacter(LastCharacter);
	}
}

void AMishiMenuController::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Menu.IsValid())
		if (UGameViewportClient* Viewport = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
			Viewport->RemoveViewportWidgetContent(Menu.ToSharedRef());
	Menu.Reset();
	Super::EndPlay(Reason);
}

void AMishiMenuController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	if (!Menu.IsValid())
		return;
	if (WasInputKeyJustPressed(EKeys::Escape) || WasInputKeyJustPressed(EKeys::BackSpace))
		Menu->Back();
	if (FMishiMenuTest::On())
		FMishiMenuTest::TickMenu(this, Menu.Get(), DeltaTime);
}

void AMishiMenuController::Go(const FString& Map, int32 CharacterIndex)
{
	if (Map.IsEmpty())
		return;
	LastCharacter = CharacterIndex;
	UE_LOG(LogMishi, Log, TEXT("menu: %s"), *Map);
	UGameplayStatics::OpenLevel(this, FName(*Map));
}

void AMishiMenuController::Quit()
{
	UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
}

// ---------------------------------------------------------------------------------------------------------------- the test trip
int32 FMishiMenuTest::Step = 0;
float FMishiMenuTest::Timer = 0.f;
bool FMishiMenuTest::bShot = false;
FString FMishiMenuTest::NextMap;

bool FMishiMenuTest::On()
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("MishiMenuTest"));
	return bOn;
}

void FMishiMenuTest::Shot(const FString& Name)
{
	const FString Dir = FPaths::ProjectSavedDir() / TEXT("MishiMenuTest");
	IFileManager::Get().MakeDirectory(*Dir, true);
	FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(Dir / Name + TEXT(".png")), true, false);
	UE_LOG(LogMishi, Log, TEXT("menu test: %s"), *Name);
}

// steps: 0 the list -> 1 the first character's page -> (her first battle: 2) -> 3 the list again -> (her first room: 4) -> quit.
// Each: wait, take the picture, a second later go on.
void FMishiMenuTest::TickMenu(AMishiMenuController* PC, SMishiMenu* Menu, float DeltaTime)
{
	Timer += DeltaTime;
	const float Wait = Step == 1 ? 1.5f : 4.f;
	if (!bShot && Timer > Wait)
	{
		Shot(Step == 0 ? TEXT("01_list") : Step == 1 ? TEXT("02_character") : TEXT("04_back"));
		bShot = true;
	}
	if (!bShot || Timer < Wait + 1.f)
		return;
	bShot = false;
	Timer = 0.f;
	if (Step == 0)
	{
		Menu->ShowCharacter(0);
		Step = 1;
	}
	else if (Step == 1)
	{
		Step = 2;
		PC->Go(Menu->FirstMap(0, false), 0);
	}
	else
	{
		NextMap = Menu->FirstMap(0, true);
		if (NextMap.IsEmpty())
		{
			PC->Quit();
			return;
		}
		Step = 4;
		PC->Go(NextMap, 0);
	}
}

void FMishiMenuTest::TickScene(APlayerController* PC, float DeltaTime)
{
	Timer += DeltaTime;
	const float Wait = 12.f;
	if (!bShot && Timer > Wait)
	{
		Shot(Step == 2 ? TEXT("03_battle") : TEXT("05_room"));
		bShot = true;
	}
	if (!bShot || Timer < Wait + 1.f)
		return;
	bShot = false;
	Timer = 0.f;
	if (Step == 2)
	{
		Step = 3;
		AMishiMenuController::OpenMenu(PC);
	}
	else
		UKismetSystemLibrary::QuitGame(PC, PC, EQuitPreference::Quit, false);
}
