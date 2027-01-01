#include "MishiPlayerController.h"
#include "MishiCameraPawn.h"
#include "MishiCouple.h"
#include "MishiDress.h"
#include "MishiMenu.h"
#include "MishiSky.h"
#include "MishiUE.h"
#include "SMishiHud.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/LightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/Level.h"
#include "Engine/LevelStreamingDynamic.h"
#include "Engine/Light.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Misc/PackageName.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Materials/MaterialInterface.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "HAL/IConsoleManager.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "InputCoreTypes.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "RenderTimer.h"
#include "DynamicRHI.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#include "ShaderCompiler.h"
#endif

namespace
{
	// NVIDIA's DLSS plugin, reached by name: the project builds and runs without it.  Its Blueprint library has static
	// functions for what is wanted here (and EnableDLSSRR knows which of Lumen's own denoisers to put aside and bring back).
	UFunction* DlssFunction(const TCHAR* Name, UObject*& OutObject)
	{
		UClass* Lib = FindObject<UClass>(nullptr, TEXT("/Script/DLSSBlueprint.DLSSLibrary"));
		OutObject = Lib ? Lib->GetDefaultObject() : nullptr;
		return Lib ? Lib->FindFunctionByName(Name) : nullptr;
	}

	/** QueryDLSSSupport / QueryDLSSRRSupport: an enum whose first value says "supported". */
	bool DlssSupported(const TCHAR* Query)
	{
		UObject* O = nullptr;
		UFunction* F = DlssFunction(Query, O);
		const FProperty* Ret = F ? F->GetReturnProperty() : nullptr;
		if (!O || !Ret || F->ParmsSize <= 0)
			return false;
		uint8* Parms = static_cast<uint8*>(FMemory_Alloca(F->ParmsSize));
		FMemory::Memset(Parms, 0xff, F->ParmsSize);
		O->ProcessEvent(F, Parms);
		return Parms[Ret->GetOffset_ForUFunction()] == 0;
	}

	/** EnableDLSS / EnableDLSSRR (bool bEnabled). */
	void DlssEnable(const TCHAR* Name, bool bOn)
	{
		UObject* O = nullptr;
		UFunction* F = DlssFunction(Name, O);
		const FBoolProperty* Arg = F ? CastField<FBoolProperty>(F->FindPropertyByName(TEXT("bEnabled"))) : nullptr;
		if (!O || !Arg)
			return;
		uint8* Parms = static_cast<uint8*>(FMemory_Alloca(F->ParmsSize));
		FMemory::Memzero(Parms, F->ParmsSize);
		Arg->SetPropertyValue_InContainer(Parms, bOn);
		O->ProcessEvent(F, Parms);
	}
}

bool AMishiPlayerController::HasDLSS()
{
	return DlssSupported(TEXT("QueryDLSSSupport"));
}

bool AMishiPlayerController::HasRayReconstruction()
{
	return DlssSupported(TEXT("QueryDLSSRRSupport"));
}

int32 AMishiPlayerController::UpscaleByName(const FString& Name)
{
	static const TCHAR* Names[] = {TEXT("tsr"), TEXT("dlaa"), TEXT("quality"), TEXT("balanced"), TEXT("performance")};
	for (int32 I = 0; I < UE_ARRAY_COUNT(Names); ++I)
		if (Name.Equals(Names[I], ESearchCase::IgnoreCase))
			return I;
	return INDEX_NONE;
}

FString AMishiPlayerController::PictureName() const
{
	static const TCHAR* Names[] = {TEXT("TSR"), TEXT("DLAA"), TEXT("DLSS quality"), TEXT("DLSS balanced"), TEXT("DLSS performance")};
	return FString(Names[FMath::Clamp(Upscale, 0, int32(UE_ARRAY_COUNT(Names)) - 1)]) + (bRayReconstruction ? TEXT(" + RR") : TEXT(""));
}

void AMishiPlayerController::SetUpscale(int32 Mode)
{
	if (bPathTracing)
		return;
	// what DLSS renders of the picture's width: all of it (DLAA: its anti-aliasing alone), two thirds, 58 %, half
	static const float Percent[] = {100.f, 100.f, 66.7f, 58.f, 50.f};
	Mode = FMath::Clamp(Mode, 0, int32(UE_ARRAY_COUNT(Percent)) - 1);
	if (Mode > 0 && !HasDLSS())
		Mode = 0;
	DlssEnable(TEXT("EnableDLSS"), Mode > 0);
	if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")))
		Var->Set(Percent[Mode], ECVF_SetByCode);
	Upscale = Mode;
	// Ray reconstruction runs inside the DLSS pass: it goes out with DLSS.  The plugin remembers on its own that it was on and
	// would bring it back with DLSS, whatever the panel shows by then - so it is told each time what is wanted here.
	if (Mode == 0)
		bRayReconstruction = false;
	DlssEnable(TEXT("EnableDLSSRR"), bRayReconstruction);
	UE_LOG(LogMishi, Log, TEXT("upscale: %s, %.0f %% of the picture rendered%s"), Mode == 0 ? TEXT("TSR") : Mode == 1 ? TEXT("DLAA") : TEXT("DLSS"), Percent[Mode],
		bRayReconstruction ? TEXT(", ray reconstruction") : TEXT(""));
}

void AMishiPlayerController::SetRayReconstruction(bool bOn)
{
	if (bPathTracing)
		return;
	bOn = bOn && Upscale > 0 && HasRayReconstruction();
	DlssEnable(TEXT("EnableDLSSRR"), bOn);
	bRayReconstruction = bOn;
	UE_LOG(LogMishi, Log, TEXT("ray reconstruction: %s"), bOn ? TEXT("on") : TEXT("off"));
}

AMishiPlayerController::AMishiPlayerController()
{
	bShowMouseCursor = true;
	bEnableClickEvents = false;
	bEnableMouseOverEvents = false;
}

AMishiCameraPawn* AMishiPlayerController::GetCam() const
{
	return Cast<AMishiCameraPawn>(GetPawn());
}

void AMishiPlayerController::MishiRoomMegaLights(int32 On)
{
	AMishiCameraPawn* P = GetCam();
	if (P && P->CanSetRoomMegaLights())
		P->SetRoomMegaLights(On != 0);
	else
		UE_LOG(LogMishi, Log, TEXT("room MegaLights: no active room, unchanged"));
}

void AMishiPlayerController::MishiWardrobe()
{
	if (!bHudShown || !Hud.IsValid() || IsTakingPhoto())
		return;
	const bool bOpen = Hud->ToggleOutfits();
	UE_LOG(LogMishi, Log, TEXT("wardrobe: %s (%d outfits)"), bOpen ? TEXT("open") : TEXT("closed"), Couple.IsValid() ? Couple->NumOutfits() : 0);
}

void AMishiPlayerController::MishiVoice(int32 Language)
{
	if (AMishiCouple* C = Couple.Get())
		C->SetVoiceLanguage(Language);
}

void AMishiPlayerController::ReturnToMishiMenu()
{
	CancelPhoto();
	AMishiMenuController::OpenMenu(this);
}

void AMishiPlayerController::BeginPlay()
{
	Super::BeginPlay();
	if (!IsLocalController())
		return;
	// (a close-up stands a hand's breadth from her face: the engine's near plane is 10 cm away and would cut into it)
	ConsoleCommand(TEXT("r.SetNearClipPlane 2"));
	FInputModeGameAndUI Mode;
	Mode.SetHideCursorDuringCapture(false);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	SetInputMode(Mode);
	if (UGameViewportClient* Viewport = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
	{
		Hud = SNew(SMishiHud).Owner(this);
		Viewport->AddViewportWidgetContent(Hud.ToSharedRef(), 10);
	}
	FString ShotsFile;
	// The picture's upscaler.  Where NVIDIA's DLSS is there (its plugin installed, a card that can) the game starts with it
	// (user 11-22: "打开默认就是dlss") - as DLAA, its anti-aliasing on the full picture: the calmest picture of those measured
	// here and a little faster than the engine's TSR; the panel's button goes on to the upscaling modes.  The command line
	// can name another (Tools/ue.ps1 -Upscale tsr | dlaa | quality | balanced | performance, -RR).
	int32 Wanted = HasDLSS() ? 1 : 0;
	FString UpscaleName;
	if (FParse::Value(FCommandLine::Get(), TEXT("MishiUpscale="), UpscaleName))
	{
		const int32 Picked = UpscaleByName(UpscaleName);
		if (Picked == INDEX_NONE)
		{
			UE_LOG(LogMishi, Warning, TEXT("-MishiUpscale=%s: not one of tsr, dlaa, quality, balanced, performance"), *UpscaleName);
		}
		else if (Picked > 0 && !HasDLSS())
		{
			UE_LOG(LogMishi, Warning, TEXT("-MishiUpscale=%s: no DLSS here (the plugin is not installed, or the card or its driver cannot)"), *UpscaleName);
		}
		else
		{
			Wanted = Picked;
		}
	}
	SetUpscale(Wanted);
	if (FParse::Param(FCommandLine::Get(), TEXT("MishiRR")))
	{
		SetRayReconstruction(true);
		if (!bRayReconstruction)
		{
			UE_LOG(LogMishi, Warning, TEXT("-MishiRR: ray reconstruction needs DLSS on (-MishiUpscale=dlaa ...) and a card that can"));
		}
	}
	if (FParse::Value(FCommandLine::Get(), TEXT("MishiShots="), ShotsFile))
		StartShots(ShotsFile);
	FString At;
	if (FParse::Value(FCommandLine::Get(), TEXT("MishiAt="), At, false))
	{
		TArray<FString> Items;
		At.TrimQuotes().ParseIntoArray(Items, TEXT(";"));
		for (const FString& Item : Items)
		{
			FString Seconds, Command;
			if (Item.Split(TEXT(":"), &Seconds, &Command))
				TimedCommands.Add({FCString::Atof(*Seconds), Command.TrimStartAndEnd().Replace(TEXT("+"), TEXT(" "))});   // ("+" for a space: no quoting on a command line)
		}
		UE_LOG(LogMishi, Log, TEXT("-MishiAt: %d commands"), TimedCommands.Num());
	}
	bPhotoQuit = FParse::Param(FCommandLine::Get(), TEXT("MishiPhotoQuit"));
}

void AMishiPlayerController::StartShots(const FString& File)
{
	FString Text;
	TSharedPtr<FJsonValue> Root;
	if (!FFileHelper::LoadFileToString(Text, *File) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid()
		|| Root->Type != EJson::Array)
	{
		UE_LOG(LogMishi, Error, TEXT("shots: %s is not a JSON list"), *File);
		ConsoleCommand(TEXT("quit"));
		return;
	}
	if (!FParse::Value(FCommandLine::Get(), TEXT("MishiShotsDir="), ShotsDir))
		ShotsDir = FPaths::ProjectSavedDir() / TEXT("MishiShots");
	IFileManager::Get().MakeDirectory(*ShotsDir, true);
	for (const TSharedPtr<FJsonValue>& V : Root->AsArray())
	{
		const TSharedPtr<FJsonObject> O = V.IsValid() && V->Type == EJson::Object ? V->AsObject() : nullptr;
		if (!O.IsValid())
			continue;
		FShot& S = Shots.AddDefaulted_GetRef();
		double N = 0.0;
		O->TryGetStringField(TEXT("name"), S.Name);
		if (O->TryGetNumberField(TEXT("phase"), N)) S.Phase = int32(N);
		if (O->TryGetNumberField(TEXT("seconds"), N)) S.Seconds = float(N);
		if (O->TryGetNumberField(TEXT("yaw"), N)) S.YawOffset = float(N);
		if (O->TryGetNumberField(TEXT("y"), N)) S.Y = float(N);
		if (O->TryGetNumberField(TEXT("outfit"), N)) S.Outfit = int32(N);
		if (O->TryGetNumberField(TEXT("zoom"), N)) S.ZoomScale = float(N);
		if (O->TryGetNumberField(TEXT("fov"), N)) S.Fov = float(N);
		O->TryGetStringField(TEXT("bone"), S.Bone);
		O->TryGetBoolField(TEXT("hud"), S.bHud);
		O->TryGetBoolField(TEXT("hide_him"), S.bHideHim);
		O->TryGetBoolField(TEXT("hide_her"), S.bHideHer);
		O->TryGetBoolField(TEXT("skill_cam"), S.bSkillCam);
		bool bFlag = false;
		if (O->TryGetBoolField(TEXT("springs"), bFlag)) S.Springs = bFlag ? 1 : 0;
		if (O->TryGetBoolField(TEXT("fx"), bFlag)) S.Fx = bFlag ? 1 : 0;
		if (O->TryGetBoolField(TEXT("hitfx"), bFlag)) S.HitFx = bFlag ? 1 : 0;
		if (O->TryGetBoolField(TEXT("sweat"), bFlag)) S.Sweat = bFlag ? 1 : 0;
		if (O->TryGetNumberField(TEXT("aura"), N)) S.Aura = int32(N);
		if (O->TryGetNumberField(TEXT("skin"), N)) S.Skin = int32(N);
		if (O->TryGetNumberField(TEXT("hair"), N)) S.Hair = int32(N);
		if (O->TryGetNumberField(TEXT("sky"), N)) S.SkyMode = int32(N);
		if (O->TryGetNumberField(TEXT("closeup"), N)) S.CloseUp = int32(N);
		if (O->TryGetNumberField(TEXT("wet"), N)) S.Wet = float(N);
		if (O->TryGetNumberField(TEXT("flush"), N)) S.Flush = float(N);
		O->TryGetStringField(TEXT("upscale"), S.Upscale);
		if (O->TryGetBoolField(TEXT("rr"), bFlag)) S.RayReconstruction = bFlag ? 1 : 0;
		if (O->TryGetNumberField(TEXT("series"), N)) S.Series = int32(N);
		const TArray<TSharedPtr<FJsonValue>>* Off = nullptr;
		if (O->TryGetArrayField(TEXT("offset"), Off) && Off && Off->Num() >= 3)
			S.BoneOffset = FVector((*Off)[0]->AsNumber(), (*Off)[1]->AsNumber(), (*Off)[2]->AsNumber());
		const TArray<TSharedPtr<FJsonValue>>* OffLocal = nullptr;
		if (O->TryGetArrayField(TEXT("offset_local"), OffLocal) && OffLocal && OffLocal->Num() >= 3)
			S.BoneOffsetLocal = FVector((*OffLocal)[0]->AsNumber(), (*OffLocal)[1]->AsNumber(), (*OffLocal)[2]->AsNumber());
		const TArray<TSharedPtr<FJsonValue>>* From = nullptr;
		if (O->TryGetArrayField(TEXT("from"), From) && From && From->Num() >= 3)
		{
			S.bFrom = true;
			S.From = FVector((*From)[0]->AsNumber(), (*From)[1]->AsNumber(), (*From)[2]->AsNumber());
		}
		const TArray<TSharedPtr<FJsonValue>>* UpAxis = nullptr;
		if (O->TryGetArrayField(TEXT("up"), UpAxis) && UpAxis && UpAxis->Num() >= 3)
		{
			S.bUp = true;
			S.Up = FVector((*UpAxis)[0]->AsNumber(), (*UpAxis)[1]->AsNumber(), (*UpAxis)[2]->AsNumber());
		}
		if (O->TryGetNumberField(TEXT("distance"), N)) S.Distance = float(N);
		if (O->TryGetNumberField(TEXT("band"), N)) S.Band = float(N);
		O->TryGetStringField(TEXT("cmd"), S.Command);
		if (O->TryGetNumberField(TEXT("drift"), N)) S.Drift = float(N);
		if (O->TryGetNumberField(TEXT("rise"), N)) S.Rise = float(N);
		if (O->TryGetNumberField(TEXT("dolly"), N)) S.Dolly = float(N);
		if (O->TryGetNumberField(TEXT("push"), N)) S.Push = float(N);
		if (O->TryGetNumberField(TEXT("at"), N)) S.At = float(N);
		if (O->TryGetNumberField(TEXT("his_style"), N)) S.HisStyle = int32(N);
		if (O->TryGetNumberField(TEXT("hold"), N)) S.Hold = float(N);
		if (O->TryGetNumberField(TEXT("delay"), N)) S.Delay = float(N);
		if (O->TryGetNumberField(TEXT("shake"), N)) S.Shake = float(N);
		if (O->TryGetNumberField(TEXT("pt"), N)) S.PathTrace = int32(N);
		if (O->TryGetNumberField(TEXT("pt_ev"), N)) S.PathTraceEv = float(N);
		if (S.Name.IsEmpty())
			S.Name = FString::Printf(TEXT("shot_%02d"), Shots.Num());
	}
	bShots = Shots.Num() > 0;
	bRecordAll = FParse::Param(FCommandLine::Get(), TEXT("MishiTour"));
	RecordFrame = 0;
	ShotIndex = -1;
	ShotClock = 0.f;
	UE_LOG(LogMishi, Log, TEXT("shots: %d from %s into %s"), Shots.Num(), *File, *ShotsDir);
}

void AMishiPlayerController::StepShots(float DeltaTime)
{
	AMishiCouple* C = Couple.Get();
	AMishiCameraPawn* Cam = GetCam();
	if (!C || !C->IsReady() || !Cam || !Cam->IsSetUp())
		return;
	if (ShotQuitFrames > 0)
	{
		// the last frame's file is written a frame or two after it was asked for
		if (--ShotQuitFrames == 0)
			ConsoleCommand(TEXT("quit"));
		return;
	}
	C->bAuto = false;
	Cam->bLimits = false;
#if WITH_EDITOR
	// Nothing is shot before everything is built.  A material whose shaders are still compiling is drawn as the engine's grey
	// default material and a texture still being built as a grey square - with a cold cache (the masters rebuilt since this
	// slice was last drawn, another machine) a whole film of them.
	if (ShotIndex < 0)
	{
		const int32 Shaders = GShaderCompilingManager ? GShaderCompilingManager->GetNumRemainingJobs() : 0;
		const int32 Assets = FAssetCompilingManager::Get().GetNumRemainingAssets();
		if (Shaders > 0 || Assets > 0)
		{
			ShotReadyFrames = 0;
			if (ShotWaitFrames++ % 150 == 0)
				UE_LOG(LogMishi, Log, TEXT("shots: waiting for %d shader jobs and %d assets to be built"), Shaders, Assets);
			return;
		}
		// (what was built asks for more: a texture brings its material in)
		if (++ShotReadyFrames < 30)
			return;
	}
#endif
	if (StillStage == 1)
	{
		// the scene is held: nothing moves until the picture is taken
		CountFrame();
		if (--StillFrames <= 0)
		{
			const FShot& Held = Shots[ShotIndex];
			if (StillSeries > 0)
			{
				// (one request a frame: the next is asked for when this one has been taken)
				if (!FScreenshotRequest::IsScreenshotRequested())
				{
					FScreenshotRequest::RequestScreenshot(ShotsDir / FString::Printf(TEXT("%s_%02d.png"), *Held.Name, Held.Series - StillSeries), Held.bHud, false);
					if (--StillSeries == 0)
						StillStage = 2;
				}
				return;
			}
			FScreenshotRequest::RequestScreenshot(ShotsDir / (Held.Name + TEXT(".png")), Held.bHud, false);
			StillStage = 2;
		}
		return;
	}
	if (StillStage == 2)
		EndStill();
	if (bRecordAll && !SoundHandle.IsValid())
	{
		SoundHandle = C->OnSound.AddWeakLambda(this, [this](const FString& Kind, const FString& File, float Volume)
		{
			FSoundMark& M = SoundMarks.AddDefaulted_GetRef();
			M.Frame = RecordFrame;
			M.Kind = Kind;
			M.File = File;
			M.Volume = Volume;
		});
		// the loop the scene started with plays on into the film
		if (!C->PlayingSfx().IsEmpty())
		{
			FSoundMark& M = SoundMarks.AddDefaulted_GetRef();
			M.Frame = 0;
			M.Kind = TEXT("sfx");
			M.File = C->PlayingSfx();
			M.Volume = C->PlayingSfxVolume();
		}
	}
	if (ShotIndex < 0 || ShotClock >= Shots[ShotIndex].Seconds)
	{
		const double Now = FPlatformTime::Seconds();
		if (ShotIndex >= 0)
		{
			FShotTime& T = ShotTimes.AddDefaulted_GetRef();
			T.Name = Shots[ShotIndex].Name;
			T.Picture = PictureName();
			T.Frames = ShotFrameCount;
			T.Seconds = Now - ShotRealStart;
			const double Per = 1.0 / FMath::Max(ShotFrameCount, 1);
			T.GameMs = ShotGameMs * Per;
			T.RenderMs = ShotRenderMs * Per;
			T.RhiMs = ShotRhiMs * Per;
			T.GpuMs = ShotGpuMs * Per;
			T.FrameMs = MoveTemp(ShotFrameMs);
		}
		ShotFrameMs.Reset();
		ShotRealStart = Now;
		ShotFrameCount = 0;
		ShotGameMs = ShotRenderMs = ShotRhiMs = ShotGpuMs = 0.0;
		++ShotIndex;
		ShotClock = 0.f;
		if (ShotIndex >= Shots.Num())
		{
			UE_LOG(LogMishi, Log, TEXT("shots: done"));
			WriteTiming();
			if (bRecordAll)
				WriteTimeline();
			ShotIndex = Shots.Num() - 1;
			ShotQuitFrames = 6;
			return;
		}
		const FShot& S = Shots[ShotIndex];
		UE_LOG(LogMishi, Log, TEXT("shot %d %s"), ShotIndex, *S.Name);       // the log's time stamps tell how long each one took
		ShotFrames.Add(RecordFrame);
		Cam->bSkillCamera = S.bSkillCam;
		if (S.Springs >= 0)
			C->bSprings = S.Springs > 0;
		if (S.Fx >= 0)
			C->bFx = S.Fx > 0;
		if (S.HitFx >= 0)
			C->bHitFx = S.HitFx > 0;
		if (S.Sweat >= 0)
			C->bSweat = S.Sweat > 0;
		if (S.Aura >= 0)
			C->AuraMode = FMath::Clamp(S.Aura, 0, 2);
		if (S.Skin >= 0)
			C->SkinVersion = FMath::Clamp(S.Skin, 0, 3);
		if (S.Hair >= 0)
			C->HairVersion = FMath::Clamp(S.Hair, 0, 2);
		if (S.SkyMode >= 0)
			SetSky(S.SkyMode);
		if (S.CloseUp >= 0)
			Cam->SetCloseUp(S.CloseUp);
		if (S.Wet > -1.5f)
			C->WetHeld = S.Wet;
		if (S.Flush > -1.5f)
			C->FlushHeld = S.Flush;
		if (!S.Upscale.IsEmpty())
		{
			const int32 Picked = UpscaleByName(S.Upscale);
			if (Picked == INDEX_NONE)
			{
				UE_LOG(LogMishi, Warning, TEXT("shot %s: \"upscale\": \"%s\" is not one of tsr, dlaa, quality, balanced, performance"), *S.Name, *S.Upscale);
			}
			else
			{
				SetUpscale(Picked);
			}
		}
		if (S.RayReconstruction >= 0)
			SetRayReconstruction(S.RayReconstruction > 0);
		bPhasePending = S.Phase >= 0 && S.Delay > 0.f;
		if (S.Phase >= 0 && !bPhasePending)
			C->GoPhase(S.Phase);
		if (S.At >= 0.f)
			C->Seek(S.At);
		if (S.Shake >= 0.f)
			Cam->ShakeShare = S.Shake;
		if (S.HisStyle >= 0)
			C->SetHisStyle(S.HisStyle);
		else
			C->SetShowHim(!S.bHideHim);
		if (C->GetHer() && C->GetHer()->IsVisible() == S.bHideHer)
			C->GetHer()->SetVisibility(!S.bHideHer, true);
		// (her outfit: the one asked for, or the one she wears put on again - the line above shows her own body)
		if (C->NumOutfits() > 1 && !S.bHideHer)
			C->SetOutfit(S.Outfit >= 0 ? S.Outfit : C->GetOutfit());
		Cam->SetFovOverride(S.Fov);
		bShotStart = true;
		ShotY = S.Y < 0.f ? Cam->DefaultY() : S.Y;
		ShotZoom = Cam->DefaultZoom() * S.ZoomScale;
		// a cut: no easing in from the last view, no temporal history of the last picture
		Cam->Cut();
		if (PlayerCameraManager)
			PlayerCameraManager->SetGameCameraCutThisFrame();
		if (Hud.IsValid())
			Hud->SetVisibility(S.bHud ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed);
		if (!S.Command.IsEmpty())
			ConsoleCommand(S.Command);
	}
	const FShot& S = Shots[ShotIndex];
	if (bPhasePending && ShotClock >= S.Delay)
	{
		C->GoPhase(S.Phase);
		bPhasePending = false;
	}
	Cam->ClearPose();
	if (!S.Bone.IsEmpty() && C->GetHer())
	{
		const FName Bone(*S.Bone);
		// (a bone of his, where her skeleton has none of that name: Bip000-R-Hand)
		const USkeletalMeshComponent* Body = C->GetHer();
		if (Body->GetBoneIndex(Bone) == INDEX_NONE && C->GetHim() && C->GetHim()->GetBoneIndex(Bone) != INDEX_NONE)
			Body = C->GetHim();
		const FQuat Q = Body->GetBoneQuaternion(Bone);
		FVector At = Body->GetBoneLocation(Bone) + S.BoneOffset + Q.RotateVector(S.BoneOffsetLocal);
		if (bShotStart)
			ShotBaseZ = At.Z;
		else if (S.Band > 0.f)
			At.Z = FMath::Clamp(At.Z, ShotBaseZ - S.Band, ShotBaseZ + S.Band);
		if (bShotStart)
		{
			ShotAt = At;
			ShotDir = Q.RotateVector(S.From.GetSafeNormal());
			ShotUp = S.bUp ? Q.RotateVector(S.Up.GetSafeNormal()) : FVector::UpVector;
		}
		else
		{
			// the bone's place is followed closely, its turning slowly: the camera neither swings with every nod nor is left
			// looking at a chin when the head goes back
			ShotAt = FMath::Lerp(ShotAt, At, 1.f - FMath::Exp(-DeltaTime / 0.2f));
			const float Turn = 1.f - FMath::Exp(-DeltaTime / 0.7f);
			ShotDir = FMath::Lerp(ShotDir, Q.RotateVector(S.From.GetSafeNormal()), Turn).GetSafeNormal();
			if (S.bUp)
				ShotUp = FMath::Lerp(ShotUp, Q.RotateVector(S.Up.GetSafeNormal()), Turn).GetSafeNormal();
		}
		Cam->SetTargetWorld(ShotAt);
		if (S.bFrom)
			Cam->SetPose(ShotAt + ShotDir * FMath::Max(S.Distance + S.Push * ShotClock, 12.f), ShotAt, ShotUp);
	}
	else
		Cam->ClearTargetWorld();
	bShotStart = false;
	Cam->SetView(Cam->DefaultYaw() + S.YawOffset + S.Drift * ShotClock, ShotY + S.Rise * ShotClock, ShotZoom * FMath::Max(1.f + S.Dolly * ShotClock, 0.05f));
	ShotClock += DeltaTime;
	CountFrame();
	if (bRecordAll)
		FScreenshotRequest::RequestScreenshot(ShotsDir / FString::Printf(TEXT("frame_%05d.bmp"), RecordFrame++), S.bHud, false);     // .bmp: no time lost packing
	else if (ShotClock >= S.Seconds && !S.Name.StartsWith(TEXT("_")))
	{
		if (S.PathTrace > 0 || S.Hold > 0.f)
			BeginStill(S);
		else
			FScreenshotRequest::RequestScreenshot(ShotsDir / (S.Name + TEXT(".png")), S.bHud, false);
	}
}

void AMishiPlayerController::HoldScene(bool bHold)
{
	// the bodies keep their pose (no clip time, no morph targets, no skinning update), the camera its place and its lens
	if (AMishiCouple* C = Couple.Get())
	{
		C->SetActorTickEnabled(!bHold);
		for (USkeletalMeshComponent* Body : {C->GetHer(), C->GetHim()})
			if (Body)
				Body->SetComponentTickEnabled(!bHold);
	}
	if (AMishiCameraPawn* Cam = GetCam())
		Cam->SetActorTickEnabled(!bHold);
}

void AMishiPlayerController::BeginStill(const FShot& S)
{
	HoldScene(true);
	bStillPathTraced = S.PathTrace > 0;
	if (bStillPathTraced)
	{
		PathTraceOn(S.PathTrace, S.PathTraceEv);
		StillFrames = S.PathTrace + 20;
	}
	else
		StillFrames = FMath::Max(1, FMath::RoundToInt(S.Hold * 30.f));
	StillSeries = bStillPathTraced ? 0 : FMath::Clamp(S.Series, 0, 99);
	StillStage = 1;
	UE_LOG(LogMishi, Log, TEXT("still %s: the pose is held for %d frames%s"), *S.Name, StillFrames, bStillPathTraced ? TEXT(", path traced") : TEXT(""));
}

void AMishiPlayerController::PathTraceOn(int32 Samples, float Ev)
{
	// Keep each variable's value and priority underneath a temporary override.
	// Explicit console commands have even higher priority, so save those separately.
	PathTraceTag = FName(*FString::Printf(TEXT("MishiPathTrace_%u"), GetUniqueID()));
	auto Override = [this](const TCHAR* Name, auto Value)
	{
		if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			if ((Var->GetFlags() & ECVF_SetByMask) == ECVF_SetByConsole)
			{
				SavedConsoleOverrides.Add(Name, Var->GetString());
				Var->Set(Value, ECVF_SetByConsole);
			}
			else
				Var->Set(Value, ECVF_SetByTemp, PathTraceTag);
		}
	};
	// the path tracer adds one sample a frame to a picture that must not change meanwhile; then its denoiser runs once
	Override(TEXT("r.PathTracing.SamplesPerPixel"), Samples);
	Override(TEXT("r.PathTracing.ProgressDisplay"), 0);
	Override(TEXT("r.ExposureOffset"), Ev);
	Override(TEXT("ShowFlag.PathTracing"), 1);
	// The ray tracing pipeline is built in the background by default, a black stand-in material drawn meanwhile: the first
	// samples of the first picture would be black where its shaders were not ready yet (README "光追管线默认在后台编译"; the
	// shot runs pass -dpcvars=...=0, the game does not).  For the picture it is built in full: the first photo may wait.
	Override(TEXT("r.RayTracing.NonBlockingPipelineCreation"), 0);
	// (the skills' effects are not in the ray tracing scene: their lights go out with them)
	if (AMishiCouple* C = Couple.Get())
		C->SetFxHidden(true);
	// The path tracer does its own anti-aliasing: while it is shown the engine runs no temporal upscaler at all, DLSS
	// neither (FSceneRenderer: "path tracer does its own anti-aliasing").  So DLSS is left switched on - switched off for
	// the still and on again after it, the card page-faulted at the next still: its network set up, 14 frames on torn
	// down again.  Two things only: a path-traced still is rendered whole, whatever share of the picture DLSS was
	// rendering; and the plugin throws a network away that has been idle for 3 frames, which would be the same setting
	// up and tearing down between every two stills - for the still it keeps it.
	Override(TEXT("r.ScreenPercentage"), 100.f);
	Override(TEXT("r.NGX.FramesUntilFeatureDestruction"), 1000000);
	bPathTracing = true;
}

void AMishiPlayerController::PathTraceOff()
{
	if (!bPathTracing)
		return;
	IConsoleManager::Get().UnsetAllConsoleVariablesWithTag(PathTraceTag, ECVF_SetByTemp);
	for (const auto& Pair : SavedConsoleOverrides)
		if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(*Pair.Key))
			Var->Set(*Pair.Value, ECVF_SetByConsole);
	SavedConsoleOverrides.Reset();
	if (AMishiCouple* C = Couple.Get())
		C->SetFxHidden(false);
	bPathTracing = false;
}

void AMishiPlayerController::TakePhoto(int32 Samples)
{
	if (bShots || StillStage != 0)
		return;
	if (PhotoStage > 0)
	{
		CancelPhoto();
		return;
	}
	AMishiCouple* C = Couple.Get();
	UWorld* World = GetWorld();
	if (!C || !C->IsReady() || !World)
		return;
	// <the user's Pictures>/Mishi: where a photo is looked for (the game's own folder is deep inside the package)
	const FString Home = FPlatformMisc::GetEnvironmentVariable(TEXT("USERPROFILE"));
	const FString Dir = Home.IsEmpty() ? FPaths::ProjectSavedDir() / TEXT("Photos") : Home / TEXT("Pictures") / TEXT("Mishi");
	IFileManager::Get().MakeDirectory(*Dir, true);
	const FString Scene = UWorld::RemovePIEPrefix(World->GetMapName());
	PhotoFile = FPaths::ConvertRelativePathToFull(Dir / FString::Printf(TEXT("%s_%s.png"), *Scene, *FDateTime::Now().ToString(TEXT("%Y%m%d_%H%M%S"))));
	PhotoSamples = FMath::Clamp(Samples, 16, 16384);
	if (Hud.IsValid())
		Hud->CloseOutfits();
	HoldScene(true);
	// (in a room the path tracer's haze takes light away on the way that the raster fog does not: the stills' +0.3 stop)
	PathTraceOn(PhotoSamples, C->Slice().Kind == TEXT("showcase") ? 0.f : 0.3f);
	PhotoFrames = PhotoSamples + 20;
	PhotoStage = 1;
	PhotoSavedAt = -1.0;
	UE_LOG(LogMishi, Log, TEXT("photo: %d samples a pixel -> %s"), PhotoSamples, *PhotoFile);
}

void AMishiPlayerController::TickPhoto()
{
	if (PhotoStage == 1)
	{
		if (--PhotoFrames <= 0)
		{
			FScreenshotRequest::RequestScreenshot(PhotoFile, false, false);
			PhotoStage = 2;
		}
	}
	else if (PhotoStage == 2 && !FScreenshotRequest::IsScreenshotRequested())
	{
		// (the request is cleared when the frame has been read back; the file is written from it)
		PathTraceOff();
		HoldScene(false);
		PhotoStage = 0;
		PhotoSavedAt = FPlatformTime::Seconds();
		UE_LOG(LogMishi, Log, TEXT("photo: saved %s"), *PhotoFile);
	}
}

void AMishiPlayerController::CancelPhoto()
{
	if (PhotoStage == 0)
		return;
	if (PhotoStage == 2 && FScreenshotRequest::IsScreenshotRequested() && FPaths::IsSamePath(FScreenshotRequest::GetFilename(), PhotoFile))
		FScreenshotRequest::Reset();
	PathTraceOff();
	HoldScene(false);
	PhotoStage = 0;
	UE_LOG(LogMishi, Log, TEXT("photo: given up"));
}

FString AMishiPlayerController::PhotoLabel() const
{
	if (PhotoStage == 1)
		return FString::Printf(TEXT("拍照中 %d/%d（P 取消）"), FMath::Clamp(PhotoSamples + 20 - PhotoFrames, 0, PhotoSamples), PhotoSamples);
	if (PhotoStage == 2)
		return TEXT("保存中");
	if (PhotoSavedAt > 0.0 && FPlatformTime::Seconds() - PhotoSavedAt < 6.0)
		return TEXT("已保存到 图片/Mishi");
	return TEXT("拍照");
}

void AMishiPlayerController::EndStill()
{
	if (bStillPathTraced)
		PathTraceOff();
	bStillPathTraced = false;
	HoldScene(false);
	StillStage = 0;
}

void AMishiPlayerController::CountFrame()
{
	// the engine's own stop watches (what "stat unit" shows), of the frame before this one
	++ShotFrameCount;
	const double Now = FPlatformTime::Seconds();
	if (ShotLastFrame > 0.0)
		ShotFrameMs.Add(float((Now - ShotLastFrame) * 1000.0));
	ShotLastFrame = Now;
	ShotGameMs += FPlatformTime::ToMilliseconds(GGameThreadTime);
	ShotRenderMs += FPlatformTime::ToMilliseconds(GRenderThreadTime);
	ShotRhiMs += FPlatformTime::ToMilliseconds(GRHIThreadTime);
	ShotGpuMs += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
}

void AMishiPlayerController::WriteTiming() const
{
	// read by Tools/bench_table.py: how fast each shot's frames came
	FIntPoint Size(0, 0);
	if (const UGameViewportClient* Viewport = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
		if (Viewport->Viewport)
			Size = Viewport->Viewport->GetSizeXY();
	FString Text = FString::Printf(TEXT("{\n  \"width\": %d, \"height\": %d,\n  \"shots\": ["), Size.X, Size.Y);
	for (int32 I = 0; I < ShotTimes.Num(); ++I)
	{
		const FShotTime& T = ShotTimes[I];
		Text += FString::Printf(TEXT("%s\n    {\"name\": \"%s\", \"picture\": \"%s\", \"frames\": %d, \"seconds\": %.4f, \"game_ms\": %.2f, \"render_ms\": %.2f, \"rhi_ms\": %.2f, \"gpu_ms\": %.2f, \"frame_ms\": ["),
			I ? TEXT(",") : TEXT(""), *T.Name.ReplaceCharWithEscapedChar(), *T.Picture, T.Frames, T.Seconds, T.GameMs, T.RenderMs, T.RhiMs, T.GpuMs);
		for (int32 F = 0; F < T.FrameMs.Num(); ++F)
			Text += FString::Printf(TEXT("%s%.2f"), F ? TEXT(", ") : TEXT(""), T.FrameMs[F]);
		Text += TEXT("]}");
	}
	Text += TEXT("\n  ]\n}\n");
	FFileHelper::SaveStringToFile(Text, *(ShotsDir / TEXT("timing.json")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}

void AMishiPlayerController::WriteTimeline() const
{
	// read by Tools/tour_audio.py: the film's sound track is mixed from the sound files as the scene played them
	// (the scene's clock in a capture: -benchmark -fps=N makes N frames a second of it)
	const double Fps = (FApp::IsBenchmarking() || FApp::UseFixedTimeStep()) && FApp::GetFixedDeltaTime() > 0.0 ? 1.0 / FApp::GetFixedDeltaTime() : 30.0;
	FString Text = FString::Printf(TEXT("{\n  \"frames\": %d,\n  \"fps\": %.3f,\n  \"shots\": ["), RecordFrame, Fps);
	for (int32 I = 0; I < ShotFrames.Num() && I < Shots.Num(); ++I)
		Text += FString::Printf(TEXT("%s\n    {\"name\": \"%s\", \"frame\": %d}"), I ? TEXT(",") : TEXT(""), *Shots[I].Name.ReplaceCharWithEscapedChar(), ShotFrames[I]);
	Text += TEXT("\n  ],\n  \"sounds\": [");
	for (int32 I = 0; I < SoundMarks.Num(); ++I)
	{
		const FSoundMark& M = SoundMarks[I];
		Text += FString::Printf(TEXT("%s\n    {\"frame\": %d, \"kind\": \"%s\", \"file\": \"%s\", \"volume\": %.3f}"), I ? TEXT(",") : TEXT(""), M.Frame, *M.Kind,
			*M.File.ReplaceCharWithEscapedChar(), M.Volume);
	}
	Text += TEXT("\n  ]\n}\n");
	FFileHelper::SaveStringToFile(Text, *(ShotsDir / TEXT("timeline.json")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}

void AMishiPlayerController::EndPlay(const EEndPlayReason::Type Reason)
{
	// Level travel and shutdown can interrupt either an interactive photo or a held shot.
	CancelPhoto();
	if (StillStage != 0)
		EndStill();
	if (SoundHandle.IsValid() && Couple.IsValid())
		Couple->OnSound.Remove(SoundHandle);
	SoundHandle.Reset();
	if (Hud.IsValid())
	{
		Hud->CloseOutfits();
		if (UGameViewportClient* Viewport = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
			Viewport->RemoveViewportWidgetContent(Hud.ToSharedRef());
	}
	Hud.Reset();
	Super::EndPlay(Reason);
}

void AMishiPlayerController::ToggleHud()
{
	bHudShown = !bHudShown;
	if (Hud.IsValid())
	{
		if (!bHudShown)
			Hud->CloseOutfits();
		Hud->SetVisibility(bHudShown ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed);
	}
}

void AMishiPlayerController::SetSceneHidden(bool bHide)
{
	UWorld* World = GetWorld();
	if (!World || bHide == bSceneHidden)
		return;
	bSceneHidden = bHide;
	if (!bHide)
	{
		for (int32 I = 0; I < HiddenScene.Num(); ++I)
		{
			AActor* A = HiddenScene[I].Get();
			if (!A)
				continue;
			A->SetActorHiddenInGame(false);
			A->SetActorEnableCollision(HiddenSceneCollided[I]);
			if (AExponentialHeightFog* Fog = Cast<AExponentialHeightFog>(A))
				Fog->GetComponent()->SetVisibility(true);
		}
		HiddenScene.Reset();
		HiddenSceneCollided.Reset();
		if (Backdrop.IsValid())
			Backdrop->Destroy();
		Backdrop.Reset();
		return;
	}
	// the stage or room: every static mesh but the sky (a sphere hundreds of metres across, scaled 400 or 20000 - it stays, for
	// the sky light's real-time capture), and the haze
	UStaticMesh* Sphere = nullptr;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* A = *It;
		if (A->IsHidden())
			continue;
		if (AStaticMeshActor* M = Cast<AStaticMeshActor>(A))
		{
			if (M->GetActorScale3D().GetMax() >= 100.0)
			{
				if (!Sphere && M->GetStaticMeshComponent())
					Sphere = M->GetStaticMeshComponent()->GetStaticMesh();
				continue;
			}
			// (and out of the camera's way: a wall it cannot see should not pull the view in)
			HiddenScene.Add(M);
			HiddenSceneCollided.Add(M->GetActorEnableCollision());
			M->SetActorHiddenInGame(true);
			M->SetActorEnableCollision(false);
		}
		else if (AExponentialHeightFog* Fog = Cast<AExponentialHeightFog>(A))
		{
			HiddenScene.Add(Fog);
			HiddenSceneCollided.Add(Fog->GetActorEnableCollision());
			Fog->SetActorHiddenInGame(true);
			Fog->GetComponent()->SetVisibility(false);
		}
	}
	// the backdrop: the sky's own sphere mesh (in every level, so in the package), 30 m round the people, the studio material
	// inside it (Tools/mishi_look.py ensure_studio_material); no collision (the camera's wall check would pull the view in),
	// no shadow, not in Lumen's scene, the distance fields or the rays - a picture behind them, nothing that lights them
	UMaterialInterface* Studio = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Mishi/Materials/M_Mishi_Studio.M_Mishi_Studio"));
	if (!Sphere || !Studio)
	{
		UE_LOG(LogMishi, Warning, TEXT("only the people: %s - the scene's sky stays behind them"), !Sphere ? TEXT("no sky sphere to borrow the mesh of") : TEXT("no /Game/Mishi/Materials/M_Mishi_Studio"));
		return;
	}
	const FVector Centre = Couple.IsValid() ? Couple->GetActorLocation() : FVector::ZeroVector;
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AStaticMeshActor* B = World->SpawnActor<AStaticMeshActor>(Centre, FRotator::ZeroRotator, P);
	if (!B)
		return;
	UStaticMeshComponent* SC = B->GetStaticMeshComponent();
	SC->SetMobility(EComponentMobility::Movable);
	SC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SC->SetCastShadow(false);
	SC->SetAffectDynamicIndirectLighting(false);
	SC->SetAffectDistanceFieldLighting(false);
	SC->SetVisibleInRayTracing(false);
	SC->bVisibleInRealTimeSkyCaptures = false;
	SC->bReceivesDecals = false;
	SC->SetStaticMesh(Sphere);
	SC->SetMaterial(0, Studio);
	B->SetActorScale3D(FVector(60.0));                 // the engine's sphere is 1 m across: 60 m
	SC->MarkRenderStateDirty();
	Backdrop = B;
	UE_LOG(LogMishi, Log, TEXT("only the people: %d actors hidden, a studio backdrop behind them"), HiddenScene.Num());
}

namespace
{
	// the game's battle stages (Assets/ROE/stages of the Unity project), what the panel calls them, and how far the stage is
	// turned about her stand point: the game's fight camera looks at a stage's palace, our showcase camera looks at her face -
	// 180 puts the palace behind her (user 12-05: "转过来"; all five checked in shots: e24 / e26 12-05, e23 / l002 / l003 12-05 later)
	struct FStageName { const TCHAR* Id; const TCHAR* Label; float Yaw; };
	const FStageName StageNames[] = {
		{TEXT("s01"), TEXT("城堡屋顶"), 0.f},                    // cheng bao wu ding - the castle roof
		{TEXT("e24_anni_s01"), TEXT("2024 周年庆"), 180.f},      // 2024 zhou nian qing
		{TEXT("e26_anni_s01"), TEXT("2026 周年庆"), 180.f},
		{TEXT("e23_steel_s02"), TEXT("宫殿舞厅"), 180.f},          // gong dian wu ting - the palace ballroom
		{TEXT("l002_s01"), TEXT("废墟竞技场"), 180.f},             // fei xu jing ji chang - the ruined arena
		{TEXT("l003_s03"), TEXT("白色花园"), 180.f},               // bai se hua yuan - the white garden
	};
	FString StageLabelOf(const FString& Id)
	{
		for (const FStageName& S : StageNames)
			if (Id == S.Id)
				return S.Label;
		return Id;
	}
}

int32 AMishiPlayerController::StageCount()
{
	if (!bStagesFound)
	{
		// (by name: Content/Mishi/Maps/stage_<id>, the packed game included - FPackageName knows its cooked packages)
		bStagesFound = true;
		for (const FStageName& S : StageNames)
		{
			const FString Map = FString::Printf(TEXT("/Game/Mishi/Maps/stage_%s"), S.Id);
			if (FPackageName::DoesPackageExist(Map))
				Stages.Add({S.Id, Map, S.Yaw});
		}
	}
	return 1 + Stages.Num();
}

FString AMishiPlayerController::StageLabel(int32 Index) const
{
	if (Index <= 0 || !Stages.IsValidIndex(Index - 1))
	{
		const FString Own = Couple.IsValid() && Couple->IsReady() ? Couple->Slice().Room : FString();
		return Own.IsEmpty() ? FString(TEXT("原场地")) : StageLabelOf(Own);       // yuan chang di - the scene's own
	}
	return StageLabelOf(Stages[Index - 1].Id);
}

void AMishiPlayerController::ShowOwnStage(bool bShow)
{
	UWorld* World = GetWorld();
	if (!World || !World->PersistentLevel)
		return;
	if (bShow)
	{
		for (int32 I = 0; I < OwnStage.Num(); ++I)
		{
			AActor* A = OwnStage[I].Get();
			if (!A)
				continue;
			if (APostProcessVolume* V = Cast<APostProcessVolume>(A))
			{
				V->bEnabled = true;
				continue;
			}
			A->SetActorHiddenInGame(false);
			A->SetActorEnableCollision(OwnStageCollided[I]);
			if (ALight* L = Cast<ALight>(A))
				L->GetLightComponent()->SetVisibility(true);
			else if (ASkyLight* S = Cast<ASkyLight>(A))
				S->GetLightComponent()->SetVisibility(true);
			else if (AExponentialHeightFog* F = Cast<AExponentialHeightFog>(A))
				F->GetComponent()->SetVisibility(true);
		}
		OwnStage.Reset();
		OwnStageCollided.Reset();
		return;
	}
	if (OwnStage.Num() > 0)
		return;                                     // put away already (from one stage to another)
	// the scene's own stage: everything of its persistent level that is not the couple - the room and the sky, the lights,
	// the sky light, the haze, the post volume
	for (AActor* A : World->PersistentLevel->Actors)
	{
		if (!A || A->IsHidden())
			continue;
		if (APostProcessVolume* V = Cast<APostProcessVolume>(A))
		{
			if (V->bEnabled)
			{
				V->bEnabled = false;
				OwnStage.Add(V);
				OwnStageCollided.Add(false);
			}
			continue;
		}
		const bool bStage = A->IsA<AStaticMeshActor>() || A->IsA<ALight>() || A->IsA<ASkyLight>() || A->IsA<AExponentialHeightFog>();
		if (!bStage)
			continue;
		OwnStage.Add(A);
		OwnStageCollided.Add(A->GetActorEnableCollision());
		A->SetActorHiddenInGame(true);
		A->SetActorEnableCollision(false);
		if (ALight* L = Cast<ALight>(A))
			L->GetLightComponent()->SetVisibility(false);
		else if (ASkyLight* S = Cast<ASkyLight>(A))
			S->GetLightComponent()->SetVisibility(false);
		else if (AExponentialHeightFog* F = Cast<AExponentialHeightFog>(A))
			F->GetComponent()->SetVisibility(false);
	}
}

void AMishiPlayerController::SetStage(int32 Index)
{
	UWorld* World = GetWorld();
	if (!World || !Couple.IsValid() || !Couple->IsReady() || Couple->Slice().Kind != TEXT("showcase"))
		return;
	const int32 N = StageCount();
	Index = ((Index % N) + N) % N;
	if (Index == StageIndex)
		return;
	SetSceneHidden(false);                          // ("only the people" works on what is shown: off while the stage changes)
	if (ULevelStreamingDynamic* Old = StageLevel.Get())
	{
		Old->SetShouldBeVisible(false);
		Old->SetShouldBeLoaded(false);
		Old->SetIsRequestingUnloadAndRemoval(true);
	}
	StageLevel.Reset();
	StageIndex = Index;
	if (Index == 0)
	{
		bHideOwnWhenShown = false;
		ShowOwnStage(true);
		UE_LOG(LogMishi, Log, TEXT("stage: the scene's own (%s)"), *StageLabel(0));
		return;
	}
	// the stage level's origin is its stand point: there it goes, turned as her home is.  The scene's own stage goes away when
	// the new one is shown (PlayerTick), not before: no empty frames while it streams in
	const FTransform Home = Couple->Home();
	const FRotator Turn = Home.Rotator() + FRotator(0.f, Stages[Index - 1].Yaw, 0.f);
	bool bOk = false;
	StageLevel = ULevelStreamingDynamic::LoadLevelInstance(World, Stages[Index - 1].Map, Home.GetLocation(), Turn, bOk);
	UE_LOG(LogMishi, Log, TEXT("stage: %s (%s) %s"), *Stages[Index - 1].Id, *Stages[Index - 1].Map, bOk ? TEXT("streaming in") : TEXT("FAILED"));
	bHideOwnWhenShown = bOk;
	if (!bOk)
	{
		StageIndex = 0;
		ShowOwnStage(true);
	}
}

void AMishiPlayerController::SetSky(int32 Mode)
{
	UWorld* World = GetWorld();
	if (!World || !Couple.IsValid() || !Couple->IsReady() || Couple->Slice().Kind != TEXT("showcase"))
		return;
	Mode = ((Mode % AMishiSky::NumModes) + AMishiSky::NumModes) % AMishiSky::NumModes;
	if (!Sky.IsValid())
	{
		if (Mode == 0)
			return;
		FActorSpawnParameters P;
		P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Sky = World->SpawnActor<AMishiSky>(Couple->Home().GetLocation(), FRotator::ZeroRotator, P);
		if (!Sky.IsValid())
			return;
	}
	Sky->Apply(Mode, Couple->Home());
	// the camera's fill on the bodies goes down as the exposure goes up (AMishiSky::FillScale)
	if (AMishiCameraPawn* Cam = GetCam())
		if (Couple->CameraFill > 0.f)
			Cam->Fill->SetIntensity(Couple->CameraFill * Sky->FillScale());
}

void AMishiPlayerController::MishiSkyClouds(float BottomKm, float HeightKm, float Coverage, float Density)
{
	if (Sky.IsValid())
		Sky->TuneClouds(BottomKm, HeightKm, Coverage, Density);
}

void AMishiPlayerController::MishiDressHelpers(int32 Mode)
{
	UMishiDress::HelperMode = FMath::Clamp(Mode, 0, 2);
	UE_LOG(LogMishi, Log, TEXT("dress helpers: mode %d"), UMishiDress::HelperMode);
}

void AMishiPlayerController::MishiSkyFog(float DensityScale, float Falloff, float MaxOpacity)
{
	if (Sky.IsValid())
		Sky->TuneFog(DensityScale, Falloff, MaxOpacity);
}

int32 AMishiPlayerController::GetSky() const
{
	return Sky.IsValid() ? Sky->GetMode() : 0;
}

float AMishiPlayerController::Axis(const FKey& Minus1, const FKey& Minus2, const FKey& Plus1, const FKey& Plus2) const
{
	float V = 0.f;
	if (IsInputKeyDown(Minus1) || IsInputKeyDown(Minus2)) V -= 1.f;
	if (IsInputKeyDown(Plus1) || IsInputKeyDown(Plus2)) V += 1.f;
	return V;
}

void AMishiPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	if (FMishiMenuTest::On())
		FMishiMenuTest::TickScene(this, DeltaTime);
	if (!Couple.IsValid())
		for (TActorIterator<AMishiCouple> It(GetWorld()); It; ++It)
		{
			Couple = *It;
			break;
		}
	// (a stage that was streamed in is shown now: the scene's own goes - also while a shot list runs)
	if (bHideOwnWhenShown && StageLevel.IsValid() && StageLevel->IsLevelVisible())
	{
		bHideOwnWhenShown = false;
		ShowOwnStage(false);
		if (Sky.IsValid())
			Sky->Refresh();                         // (a sky of ours on: the new stage's own sky and sun go too)
	}
	if (bShots)
	{
		StepShots(DeltaTime);
		return;
	}
	// -MishiAt's commands, once the couple is there; -MishiPhotoQuit: a few frames after a photo was saved (the file is written
	// from the frame read back)
	if (Couple.IsValid() && Couple->IsReady())
	{
		PlayClock += DeltaTime;
		for (int32 I = TimedCommands.Num() - 1; I >= 0; --I)
			if (PlayClock >= TimedCommands[I].At)
			{
				UE_LOG(LogMishi, Log, TEXT("-MishiAt %.1f s: %s"), TimedCommands[I].At, *TimedCommands[I].Command);
				ConsoleCommand(TimedCommands[I].Command);
				TimedCommands.RemoveAt(I);
			}
	}
	if (bPhotoQuit && PhotoStage == 0 && PhotoSavedAt > 0.0 && ++PhotoQuitFrames == 30)
		ConsoleCommand(TEXT("quit"));
	if (PhotoStage > 0)
	{
		// (a photo is being made: the scene and the view stay as they are - a turned camera would start the path tracer over)
		TickPhoto();
		if (PhotoStage > 0 && (WasInputKeyJustPressed(EKeys::P) || WasInputKeyJustPressed(EKeys::Escape)))
			CancelPhoto();
		bHadCursor = false;
		return;
	}
	AMishiCouple* C = Couple.Get();
	AMishiCameraPawn* Cam = GetCam();

	// drags: the cursor's own pixels (the panel's buttons take their clicks before the game sees them)
	float X = 0.f, Y = 0.f;
	const bool bHave = GetMousePosition(X, Y);
	const FVector2D Cursor(X, Y);
	if (Cam && bHave && bHadCursor)
	{
		const FVector2D D = Cursor - LastCursor;
		// Blender's way as well (user 12-06): the middle button - or Alt with the left, Blender's "emulate 3 button mouse" -
		// turns the view round her, with Shift it moves the view (up, down, aside), with Ctrl it goes in and out
		const bool bAlt = IsInputKeyDown(EKeys::LeftAlt) || IsInputKeyDown(EKeys::RightAlt);
		const bool bShift = IsInputKeyDown(EKeys::LeftShift) || IsInputKeyDown(EKeys::RightShift);
		const bool bCtrl = IsInputKeyDown(EKeys::LeftControl) || IsInputKeyDown(EKeys::RightControl);
		const bool bLeft = IsInputKeyDown(EKeys::LeftMouseButton);
		const bool bBlender = IsInputKeyDown(EKeys::MiddleMouseButton) || (bAlt && bLeft);
		if (bBlender)
		{
			MiddleTravel += D.Size();
			if (bShift) Cam->Pan(D.X, D.Y);
			else if (bCtrl) Cam->ZoomBy(-D.Y * 0.05f);
			else Cam->Turn(D.X, D.Y);
		}
		else if (bLeft)
		{
			if (bShift) Cam->Pan(D.X, D.Y);
			else Cam->Turn(D.X, D.Y);
		}
		if (IsInputKeyDown(EKeys::RightMouseButton))
			Cam->Pan(D.X, D.Y);
	}
	LastCursor = Cursor;
	bHadCursor = bHave;
	if (Cam)
	{
		if (WasInputKeyJustPressed(EKeys::MouseScrollUp)) Cam->ZoomBy(1.f);
		if (WasInputKeyJustPressed(EKeys::MouseScrollDown)) Cam->ZoomBy(-1.f);
		// the middle button clicked without a drag (or Home): the game's own view again
		if (WasInputKeyJustPressed(EKeys::MiddleMouseButton)) MiddleTravel = 0.f;
		if ((WasInputKeyJustReleased(EKeys::MiddleMouseButton) && MiddleTravel < 4.f) || WasInputKeyJustPressed(EKeys::Home)) Cam->ResetView();
		if (WasInputKeyJustPressed(EKeys::F)) Cam->SetCloseUp((Cam->GetCloseUp() + 1) % 3);     // the face, the chest, the orbit
		if (WasInputKeyJustPressed(EKeys::LeftBracket)) Cam->FovBy(-5.f);                       // the field of view: narrower / wider
		if (WasInputKeyJustPressed(EKeys::RightBracket)) Cam->FovBy(5.f);
		Cam->Keys(DeltaTime,
			Axis(EKeys::Left, EKeys::A, EKeys::Right, EKeys::D),
			Axis(EKeys::Down, EKeys::S, EKeys::Up, EKeys::W),
			Axis(EKeys::PageUp, EKeys::Q, EKeys::PageDown, EKeys::E));
	}
	if (C)
	{
		const FKey Phases[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight,
			EKeys::Nine, EKeys::Zero};
		for (int32 I = 0; I < UE_ARRAY_COUNT(Phases) && I < C->Slice().Phases.Num(); ++I)
			if (WasInputKeyJustPressed(Phases[I]))
			{
				C->bAuto = false;            // (picked by hand: it stays)
				C->GoPhase(I);
			}
		if (WasInputKeyJustPressed(EKeys::SpaceBar)) C->bAuto = !C->bAuto;
		if (WasInputKeyJustPressed(EKeys::V)) C->SetVoiceLanguage((C->VoiceLanguage + 1) % 3);
		if (WasInputKeyJustPressed(EKeys::Y)) C->bHitFx = !C->bHitFx;          // the hits' weight: stop, blow, ghosts (12-20)
		if (WasInputKeyJustPressed(EKeys::M)) C->SetShowHim(!C->bShowHim);                                 // him: there / hidden
		if (WasInputKeyJustPressed(EKeys::K) && C->bShowHim) C->SetHisStyle(1 - C->HisShownStyle);         // his skin / the game's silhouette
		if (WasInputKeyJustPressed(EKeys::X)) C->SetSfx(!C->bSfx);
		if (WasInputKeyJustPressed(EKeys::B)) C->bSkinState = !C->bSkinState;
		if (WasInputKeyJustPressed(EKeys::G)) C->bSweat = !C->bSweat;                                      // with sweat / a dry skin
		if (WasInputKeyJustPressed(EKeys::N)) C->SkinVersion = (C->SkinVersion + 3) % 4;        // 3 -> 2 -> 1 -> 0 -> 3
		if (WasInputKeyJustPressed(EKeys::J)) C->HairVersion = (C->HairVersion + 2) % 3;        // the hair: 2 -> 1 -> 0 -> 2
		if (WasInputKeyJustPressed(EKeys::I)) MishiWardrobe();
		if (WasInputKeyJustPressed(EKeys::C) && C->NumOutfits() > 1) C->SetOutfit((C->GetOutfit() + 1) % C->NumOutfits());   // the next outfit
		if (WasInputKeyJustPressed(EKeys::U)) C->ToggleClothes();                                           // clothes off / on
	}
	if (WasInputKeyJustPressed(EKeys::H)) ToggleHud();
	if (WasInputKeyJustPressed(EKeys::O)) SetSceneHidden(!bSceneHidden);       // only the people: the scene hidden, a studio behind
	if (WasInputKeyJustPressed(EKeys::L)) SetStage(StageIndex + 1);            // a battle scene's next stage
	if (WasInputKeyJustPressed(EKeys::T)) SetSky(GetSky() + 1);                // the sky: the scene's own -> dawn -> noon -> dusk -> night
	if (WasInputKeyJustPressed(EKeys::P)) TakePhoto();                         // a path-traced photo -> Pictures/Mishi
	// back to the menu, where the build has one (the packaged game: Tools/package.ps1)
	if (WasInputKeyJustPressed(EKeys::Escape) && !(Hud.IsValid() && Hud->CloseOutfits()))
		ReturnToMishiMenu();
}
