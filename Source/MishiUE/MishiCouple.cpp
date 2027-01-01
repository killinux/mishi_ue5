#include "MishiCouple.h"
#include "MishiDress.h"
#include "MishiUE.h"
#include "MishiAnimInstance.h"
#include "Animation/AnimSequence.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "HAL/PlatformTime.h"
#include "ProceduralMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Misc/PackageName.h"
#include "Sound/SoundBase.h"
#include "Misc/Paths.h"

AMishiCouple::AMishiCouple()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	Origin = CreateDefaultSubobject<USceneComponent>(TEXT("Origin"));
	RootComponent = Origin;
	Her = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Her"));
	Her->SetupAttachment(Origin);
	His = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("His"));
	His->SetupAttachment(Origin);
	Dress = CreateDefaultSubobject<UMishiDress>(TEXT("Dress"));
	Dress->SetupAttachment(Her);
	Dress->BoundsScale = 6.f;
	Dress->LightingChannels.bChannel0 = false;
	Dress->LightingChannels.bChannel1 = true;
	Dress->SetVisibility(false);
	for (USkeletalMeshComponent* Body : {Her.Get(), His.Get()})
	{
		Body->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		Body->AnimClass = UMishiAnimInstance::StaticClass();
		Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->bEnableUpdateRateOptimizations = false;
		// the mesh's bounds are those of its standing pose: lying down, the head is outside them, and a close-up of the face
		// culled the whole body.  Wide bounds: two bodies in one room are never worth culling.
		Body->BoundsScale = 6.f;
		// the bodies are lit on channel 1 only: the room's hard sun (channel 0) does not burn the skin out - a weaker twin of it
		// on channel 1 does the sun on skin (Tools/mishi_look.py puts every other light on both channels)
		Body->LightingChannels.bChannel0 = false;
		Body->LightingChannels.bChannel1 = true;
	}
	Voice = CreateDefaultSubobject<UAudioComponent>(TEXT("Voice"));
	Voice->SetupAttachment(Origin);
	Voice->bAutoActivate = false;
	Music = CreateDefaultSubobject<UAudioComponent>(TEXT("Music"));
	Music->SetupAttachment(Origin);
	Music->bAutoActivate = false;
	Music->bIsUISound = true;              // the room's music is not placed in the room
	Sfx = CreateDefaultSubobject<UAudioComponent>(TEXT("Sfx"));
	Sfx->SetupAttachment(Origin);
	Sfx->bAutoActivate = false;
	// the skills' effects: a mesh rebuilt every frame from the bake (its vertices are the world's: it does not go with the
	// actor), and the lights their particles carry
	FxMesh = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("FxMesh"));
	FxMesh->SetupAttachment(Origin);
	FxMesh->SetUsingAbsoluteLocation(true);
	FxMesh->SetUsingAbsoluteRotation(true);
	FxMesh->SetUsingAbsoluteScale(true);
	FxMesh->SetCastShadow(false);
	FxMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FxMesh->bUseAsyncCooking = false;
	FxMesh->bAffectDynamicIndirectLighting = false;
	FxMesh->SetVisibleInRayTracing(false);
	AuraMesh = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("AuraMesh"));
	AuraMesh->SetupAttachment(Origin);
	AuraMesh->SetUsingAbsoluteLocation(true);
	AuraMesh->SetUsingAbsoluteRotation(true);
	AuraMesh->SetUsingAbsoluteScale(true);
	AuraMesh->SetCastShadow(false);
	AuraMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AuraMesh->bUseAsyncCooking = false;
	AuraMesh->bAffectDynamicIndirectLighting = false;
	AuraMesh->SetVisibleInRayTracing(false);
	for (int32 I = 0; I < 3; ++I)
	{
		UPointLightComponent* L = CreateDefaultSubobject<UPointLightComponent>(FName(*FString::Printf(TEXT("FxLight%d"), I)));
		L->SetupAttachment(Origin);
		L->SetUsingAbsoluteLocation(true);
		L->SetMobility(EComponentMobility::Movable);
		L->SetVisibility(false);
		L->CastShadows = false;
		L->IntensityUnits = ELightUnits::Candelas;
		L->Intensity = 0.f;
		L->AttenuationRadius = 600.f;
		L->SourceRadius = 8.f;
		L->SoftSourceRadius = 20.f;
		L->LightingChannels.bChannel0 = true;       // the stage and her alike
		L->LightingChannels.bChannel1 = true;
		FxLights.Add(L);
	}
}

bool AMishiCouple::LoadSlice()
{
	FString Error;
	if (SliceJson.IsEmpty())
	{
		UE_LOG(LogMishi, Warning, TEXT("%s: no slice.json text (run Tools/import_slice.py)"), *GetName());
		return false;
	}
	if (!Data.Parse(SliceJson, Error))
	{
		UE_LOG(LogMishi, Error, TEXT("%s: %s"), *GetName(), *Error);
		return false;
	}
	return true;
}

void AMishiCouple::PlaceBodies()
{
	if (HerMesh && Her->GetSkeletalMeshAsset() != HerMesh)
		Her->SetSkeletalMeshAsset(HerMesh);
	if (HisMesh && His->GetSkeletalMeshAsset() != HisMesh)
		His->SetSkeletalMeshAsset(HisMesh);
	if (!HisMesh || !Data.bMale)
		HisStyle = 2;                           // a scene without him
	Her->SetRelativeTransform(Data.FemaleOffset.ToUE());
	His->SetRelativeTransform(Data.MaleOffset.ToUE());
	SetHisStyle(HisStyle);
}

void AMishiCouple::SetHisStyle(int32 Style)
{
	HisStyle = FMath::Clamp(Style, 0, 2);
	if (HisStyle != 2)
		HisShownStyle = HisStyle;
	bShowHim = HisStyle != 2;
	His->SetVisibility(bShowHim);
	// the body's slot keeps the name of the Unity project's stand-in material
	UMaterialInterface* Body = HisStyle == 1 && HisBodySilhouette ? HisBodySilhouette.Get() : HisBodySkin.Get();
	if (Body && His->GetMaterialIndex(TEXT("MaleBody")) != INDEX_NONE)
		His->SetMaterialByName(TEXT("MaleBody"), Body);
	UMaterialInterface* Eyes = HisStyle == 1 && HisBodySilhouette ? HisBodySilhouette.Get() : HisEyes.Get();
	if (Eyes && His->GetMaterialIndex(TEXT("MaleEyes")) != INDEX_NONE)
		His->SetMaterialByName(TEXT("MaleEyes"), Eyes);
}

void AMishiCouple::StepSkin(float DeltaSeconds)
{
	// sweat and blush go towards the phase's level, as the scene builds up
	static const float FlushByPhase[4] = {0.1f, 0.35f, 0.6f, 0.9f};
	static const float WetByPhase[4] = {0.f, 0.2f, 0.45f, 0.8f};
	const int32 Ph = FMath::Clamp(PhaseNow, 0, 3);
	const float K = SkinEase > 0.f ? 1.f - FMath::Exp(-DeltaSeconds / SkinEase) : 1.f;
	Flush = FlushHeld >= 0.f ? FMath::Min(FlushHeld, 1.f) : FMath::Lerp(Flush, bSkinState ? FlushByPhase[Ph] : 0.f, K);
	// (switched off, the sweat is gone in a second - a switch between two looks, not a body cooling down)
	const float KDry = 1.f - FMath::Exp(-DeltaSeconds / 0.6f);
	Wet = WetHeld >= 0.f ? FMath::Min(WetHeld, 1.f) : bSweat ? FMath::Lerp(Wet, bSkinState ? WetByPhase[Ph] : 0.f, K) : FMath::Lerp(Wet, 0.f, KDry);
	if (SkinCollection)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, SkinCollection, TEXT("Wet"), Wet);
		UKismetMaterialLibrary::SetScalarParameterValue(this, SkinCollection, TEXT("Flush"), Flush);
		UKismetMaterialLibrary::SetScalarParameterValue(this, SkinCollection, TEXT("SkinColour"), SkinVersion >= 3 ? 1.f : 0.f);
		UKismetMaterialLibrary::SetScalarParameterValue(this, SkinCollection, TEXT("SkinBaked"), SkinVersion >= 2 ? 1.f : 0.f);
		UKismetMaterialLibrary::SetScalarParameterValue(this, SkinCollection, TEXT("SkinRelief"), SkinVersion >= 1 ? 1.f : 0.f);
		UKismetMaterialLibrary::SetScalarParameterValue(this, SkinCollection, TEXT("HairX4"), HairVersion >= 1 ? 1.f : 0.f);
		UKismetMaterialLibrary::SetScalarParameterValue(this, SkinCollection, TEXT("HairModel"), HairVersion >= 2 ? 1.f : 0.f);
	}
}

void AMishiCouple::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (LoadSlice())
		PlaceBodies();
}

void AMishiCouple::BeginPlay()
{
	Super::BeginPlay();
	bReady = LoadSlice();
	if (!bReady)
		return;
	PrepareCues();
	PlaceBodies();
	HomeXform = GetActorTransform();
	bHome = true;
	if (Data.Kind != TEXT("eros"))
		bSkinState = false;                     // blush and sweat follow the eros mode's four phases; a showcase's phases are buttons
	if (!SkinCollection)
	{
		// a level made before the importer set it (see the header): the collection every skin material reads
		SkinCollection = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Mishi/Materials/MPC_Mishi.MPC_Mishi"));
		if (!SkinCollection)
			UE_LOG(LogMishi, Warning, TEXT("no MPC_Mishi: the skin shows no sweat and no blush"));
	}
	if (!GhostMaterial)
		GhostMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Mishi/Materials/Hit/M_Mishi_Ghost.M_Mishi_Ghost"));
	if (!HitSparks && FPackageName::DoesPackageExist(TEXT("/Game/Mishi/Fx/NS_MishiHitSparks")))
		HitSparks = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Mishi/Fx/NS_MishiHitSparks.NS_MishiHitSparks"));
	// the bodies' poses after this actor's tick, which sets their clips and times
	Her->AddTickPrerequisiteActor(this);
	His->AddTickPrerequisiteActor(this);
	if (!Player(Her) || (HisMesh && Data.bMale && !Player(His)))
		UE_LOG(LogMishi, Error, TEXT("%s: the bodies have no MishiAnimInstance"), *GetName());
	// her bone cloth (hair, chains, skirt over the clips) and the skills' baked effects, where the slice has them
	if (UMishiAnimInstance* A = Player(Her))
	{
		A->SetSprings(Data.Springs);
		A->FloorZ = float(GetActorLocation().Z);
		A->bSpringsOn = bSprings;
	}
	if (!Data.Effects.IsEmpty())
	{
		const FString Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / Data.Effects);
		Fx.LightScale = FxLightScale;
		Fx.Load(Folder);
		Fx.Prewarm(FxMesh, FxMaterials, GetActorLocation() + FVector(0.0, 0.0, 100.0));
		if (!Data.AuraAction.IsEmpty())
			Aura.Load(Folder, true);
	}
	if (USoundBase* Bgm = FindSound(Data.MusicFile))
	{
		Music->SetSound(Bgm);
		Music->SetVolumeMultiplier(Data.MusicVolume);
		Music->Play();
	}
	PhaseNow = 0;
	LineIndex = 0;
	LineTimer = 0.f;
	FString First = Data.StateFor(0, 0);
	Enter(First.IsEmpty() ? Data.Parts[0].Name : First, 0.f);
	ResetAutoTimer();
	UE_LOG(LogMishi, Log, TEXT("%s: %s (%s) in room %s - %d parts, %d rules, her %d clips, his %d clips, %d sounds"), *GetName(), *Data.Title,
		*Data.Posture, *Data.Room, Data.Parts.Num(), Data.Rules.Num(), HerClips.Num(), HisClips.Num(), Sounds.Num());
}

UMishiAnimInstance* AMishiCouple::Player(USkeletalMeshComponent* Body) const
{
	return Body ? Cast<UMishiAnimInstance>(Body->GetAnimInstance()) : nullptr;
}

UAnimSequence* AMishiCouple::FindClip(const TArray<TObjectPtr<UAnimSequence>>& Clips, const FString& Name) const
{
	if (Name.IsEmpty())
		return nullptr;
	for (UAnimSequence* S : Clips)
		if (S && S->GetName() == Name)
			return S;
	for (UAnimSequence* S : Clips)
		if (S && S->GetName().EndsWith(TEXT("_") + Name))
			return S;
	return nullptr;
}

USoundBase* AMishiCouple::FindSound(const FString& File) const
{
	if (File.IsEmpty())
		return nullptr;
	const FString Stem = FPaths::GetBaseFilename(File);
	for (USoundBase* S : Sounds)
		if (S && S->GetName() == Stem)
			return S;
	return nullptr;
}

FString AMishiCouple::CurrentPart() const
{
	const FMishiPart* P = PartNow();
	return P ? P->Name : FString();
}

FString AMishiCouple::CurrentLine() const
{
	return Data.Lines.IsValidIndex(LineIndex) ? Data.Lines[LineIndex].Zh : FString();
}

void AMishiCouple::SetOutfit(int32 Index)
{
	if (!Data.Outfits.IsValidIndex(Index))
		return;
	const FMishiOutfit& O = Data.Outfits[Index];
	USkeletalMesh* Mesh = nullptr;
	if (!O.Mesh.IsEmpty())
	{
		Mesh = LoadObject<USkeletalMesh>(nullptr, *O.Mesh);
		if (!Mesh)
		{
			UE_LOG(LogMishi, Warning, TEXT("%s: outfit %s: no mesh %s"), *GetName(), *O.Label, *O.Mesh);
			return;
		}
	}
	OutfitIndex = Index;
	if (!O.bNude)
		DressedIndex = Index;
	if (!Mesh)
	{
		// her own body again
		Dress->Wear(nullptr, nullptr);
		ShowHerBody(true);
		return;
	}
	// the other body rides on hers: every bone of the same name where hers is (her clips, her bone cloth), the rest under their
	// parents; hers stays animated (it is always ticked) but out of the picture
	Dress->Wear(Mesh, Her);
	ShowHerBody(false);
}

void AMishiCouple::ShowHerBody(bool bShow)
{
	// A toy she carries is in her own body's file (the Unity export's Carry: a room's cushion she leans on, a wand in her hand -
	// her clips move it).  Its slot has the stand-in material's name as his body's has (the game draws the cushion as it draws
	// him) or the toy's own (pc_toy001_nk).  It is not her: it stays where it is when another body rides on hers - only her
	// own sections go (12-26: dressed, she leaned on nothing; Luf's posture 19 would have held nothing).
	const TArray<FName> Names = Her->GetMaterialSlotNames();
	TArray<int32> Toys;
	for (int32 I = 0; I < Names.Num(); ++I)
		if (Names[I] == TEXT("MaleBody") || Names[I].ToString().Contains(TEXT("toy"), ESearchCase::IgnoreCase))
			Toys.Add(I);
	if (Toys.Num() == 0)
	{
		Her->SetVisibility(bShow);
		return;
	}
	Her->SetVisibility(true);
	const int32 Slots = Her->GetNumMaterials();
	for (int32 Lod = 0; Lod < Her->GetNumLODs(); ++Lod)
		for (int32 I = 0; I < Slots; ++I)
			if (!Toys.Contains(I))
				Her->ShowMaterialSection(I, INDEX_NONE, bShow, Lod);       // (no section named: the slot itself)
}

void AMishiCouple::ToggleClothes()
{
	const int32 Nude = NudeOutfit();
	if (Nude < 0)
		return;
	if (OutfitIndex != Nude)
	{
		SetOutfit(Nude);
		return;
	}
	// dressed again: in what she wore before - or, where her own body is the nude one (a room), in the first outfit
	int32 Back = DressedIndex;
	if (Back == Nude || !Data.Outfits.IsValidIndex(Back))
		Back = Data.Outfits.IndexOfByPredicate([](const FMishiOutfit& O) { return !O.bNude; });
	if (Back >= 0)
		SetOutfit(Back);
}

void AMishiCouple::GoPhase(int32 Wanted)
{
	if (!bReady)
		return;
	const FString To = Data.StateFor(PhaseNow, Wanted);
	if (To.IsEmpty())
		return;
	Enter(To, 0.25f);
	PhaseNow = Wanted;
	ResetAutoTimer();
}

void AMishiCouple::Enter(const FString& PartName, float Blend)
{
	const int32 Index = Data.Parts.IndexOfByPredicate([&PartName](const FMishiPart& P) { return P.Name == PartName; });
	if (Index == INDEX_NONE)
	{
		UE_LOG(LogMishi, Warning, TEXT("%s: no part %s"), *GetName(), *PartName);
		return;
	}
	PartIndex = Index;
	PartTime = 0.f;
	CueIndex = 0;
	// (a skill cut short: no more ghosts of it, and a hit stop of its last blow lets go)
	GhostEmitLeft = 0.f;
	if (HitStopUntil > 0.0)
	{
		HitStopUntil = 0.0;
		if (UWorld* W = GetWorld())
			UGameplayStatics::SetGlobalTimeDilation(W, 1.f);
	}
	// a part cut short (another button in the middle of a skill): the unit goes back to its place, the game's camera lets go
	if (bHome && !(bMoving ? MoveTo : GetActorLocation()).Equals(HomeXform.GetLocation(), 1.0))
		StartMove(HomeXform.GetLocation(), 0.2f);
	OnCamera.Broadcast(0.f, 0.f, FVector::ZeroVector, FQuat::Identity);
	const FMishiPart& P = Data.Parts[Index];
	if (P.Phase >= 0)
		PhaseNow = P.Phase;
	if (P.bLoop)
		ResetAutoTimer();                       // a one-shot came back to its loop: the auto mode stays the loop's own time
	if (UMishiAnimInstance* A = Player(Her))
		A->Play(FindClip(HerClips, P.FemaleClip), P.bLoop, Blend);
	if (UMishiAnimInstance* A = Player(His))
		A->Play(FindClip(HisClips, P.MaleClip), P.bLoop, Blend);
	ApplyShapes();
	ApplySfx(P.Name);
	PlayVoice(P.Name);
}

void AMishiCouple::Seek(float Seconds)
{
	const FMishiPart* P = PartNow();
	if (!P)
		return;
	const FString Name = P->Name;
	Enter(Name, 0.f);
	PartTime = FMath::Max(Seconds, 0.f);
	if (UMishiAnimInstance* A = Player(Her))
		A->Advance(PartTime);
	if (UMishiAnimInstance* A = Player(His))
		A->Advance(PartTime);
	ApplyShapes();
	SkipCues();
	if (UMishiAnimInstance* A = Player(Her))
		A->ResetSprings();                      // the cloth starts again from this pose
}

FVector AMishiCouple::MoveGoal(const FMishiCue& C) const
{
	// "attack": up to Radius metres in front of the one she fights; anything else: back to her place
	if (C.Move != TEXT("attack"))
		return HomeXform.GetLocation();
	const double Far = Data.Target.Size();
	const FVector AtU = Far > C.Radius ? Data.Target * ((Far - C.Radius) / Far) : FVector::ZeroVector;
	return HomeXform.TransformPosition(MishiSpace::Position(AtU));
}

void AMishiCouple::StartMove(const FVector& To, float Seconds)
{
	MoveFrom = GetActorLocation();
	MoveTo = To;
	MoveClock = 0.f;
	MoveSeconds = FMath::Max(Seconds, 0.01f);
	bMoving = true;
}

void AMishiCouple::StepMove(float DeltaSeconds)
{
	if (!bMoving)
		return;
	MoveClock += DeltaSeconds;
	const float A = FMath::Clamp(MoveClock / MoveSeconds, 0.f, 1.f);
	SetActorLocation(FMath::Lerp(MoveFrom, MoveTo, A));
	bMoving = A < 1.f;
}

void AMishiCouple::SkipCues()
{
	// a seek: what the timeline did before this moment has happened - the unit stands where its moves took it, the game's
	// camera runs if this is inside its time; the sounds are over
	const FMishiPart* P = PartNow();
	const TArray<FMishiCue>* List = P ? Data.Cues.Find(P->Name) : nullptr;
	bMoving = false;
	if (bHome)
		SetActorLocation(HomeXform.GetLocation());
	if (!List)
		return;
	while (CueIndex < List->Num() && (*List)[CueIndex].Time <= PartTime)
	{
		const FMishiCue& C = (*List)[CueIndex++];
		if (C.Kind == 4 && bHome)
		{
			StartMove(MoveGoal(C), C.Duration);
			StepMove(PartTime - C.Time);
		}
		else if (C.Kind == 5 && PartTime < C.Time + C.Duration)
			OnCamera.Broadcast(C.Time + C.Duration - PartTime, C.Fov, C.Pos, C.Rot);
		else if (C.Kind == 6 && bFx)
			Fx.Play(C.Action, PartTime - C.Time, FxMesh, FxMaterials);
		else if (C.Kind == 9 && bHitFx && PartTime < C.Time + C.Duration)
		{
			// (12-20: shots seek into a skill - her ghosts' run started before this moment goes on for what is left of it)
			GhostEmitLeft = C.Time + C.Duration - PartTime;
			GhostEvery = FMath::Max(C.Frequency, 0.02f);
			GhostLife = FMath::Max(C.Radius, 0.05f);
			GhostColour = C.Colour;
			GhostTimer = 0.f;
		}
	}
}

void AMishiCouple::SetShowHim(bool bShow)
{
	SetHisStyle(bShow ? HisShownStyle : 2);
}

void AMishiCouple::PrepareCues()
{
	// Several poses share a voice list. Match the full clip token (eros02_p1, etc.),
	// keeping a playable same-part fallback for poses that intentionally share a line.
	TArray<FMishiVoice> Selected;
	for (const FMishiPart& P : Data.Parts)
	{
		const FMishiVoice* Best = nullptr;
		const FString Token = TEXT("_") + P.FemaleClip + TEXT("_");
		for (const FMishiVoice& V : Data.Voices)
		{
			if (V.Part != P.Name || (!FindSound(V.Jp) && !FindSound(V.En)))
				continue;
			const bool bMatches = !P.FemaleClip.IsEmpty() && (V.Jp.Contains(Token) || V.En.Contains(Token));
			if (!Best || bMatches)
				Best = &V;
			if (bMatches)
				break;
		}
		if (Best)
		{
			Selected.Add(*Best);
			UE_LOG(LogMishi, Verbose, TEXT("voice part %s clip=%s jp=%s en=%s"), *P.Name, *P.FemaleClip, *Best->Jp, *Best->En);
		}
	}
	Data.Voices = MoveTemp(Selected);
	bHasVoices = !Data.Voices.IsEmpty();
	bHasSfx = Data.Sfx.ContainsByPredicate([this](const FMishiSfx& X) { return FindSound(X.File) != nullptr; });
	bHasHitFx = false;
	for (auto& Pair : Data.Cues)
	{
		for (FMishiCue& C : Pair.Value)
		{
			// Older battle timelines store some spoken lines as one-shot effects.
			// Route them through the stoppable voice component, including single-language lines.
			if (C.Kind == 0 && FPaths::GetCleanFilename(C.File).StartsWith(TEXT("vo_")))
			{
				C.Kind = 1;
				const FString Stem = FPaths::GetBaseFilename(C.File, false);
				if (Stem.EndsWith(TEXT("_jp")) || Stem.EndsWith(TEXT("_en")))
				{
					const FString Ext = FPaths::GetExtension(C.File, true);
					C.Jp = Stem.LeftChop(2) + TEXT("jp") + Ext;
					C.En = Stem.LeftChop(2) + TEXT("en") + Ext;
				}
				else
					C.Jp = C.En = C.File;
				UE_LOG(LogMishi, Verbose, TEXT("voice cue %s file=%s"), *Pair.Key, *C.File);
			}
			if (C.Kind == 0 && FindSound(C.File))
				bHasSfx = true;
			if (C.Kind == 1 && (FindSound(C.Jp) || FindSound(C.En)))
				bHasVoices = true;
			if (C.Kind >= 7 && C.Kind <= 10)
				bHasHitFx = true;
		}
	}
}

void AMishiCouple::SetVoiceLanguage(int32 Language)
{
	Language = FMath::Clamp(Language, 0, 2);
	if (Language == VoiceLanguage)
		return;
	VoiceLanguage = Language;
	Voice->Stop();
	OnSound.Broadcast(TEXT("voice"), FString(), 0.f);
	UE_LOG(LogMishi, Log, TEXT("voice language: %d"), VoiceLanguage);
}

void AMishiCouple::PlayVoice(const FString& PartName)
{
	const FMishiVoice* V = Data.Voices.FindByPredicate([&PartName](const FMishiVoice& X) { return X.Part == PartName; });
	if (V)
		PlayLine(PartName, V->Jp, V->En, 1.f);
}

void AMishiCouple::PlayLine(const FString& PartName, const FString& Jp, const FString& En, float Volume)
{
	if (VoiceLanguage == 0)
	{
		UE_LOG(LogMishi, Verbose, TEXT("voice muted %s"), *PartName);
		return;
	}
	const FString* File = VoiceLanguage == 1 ? &Jp : &En;
	USoundBase* Sound = FindSound(*File);
	if (!Sound)
	{
		File = VoiceLanguage == 1 ? &En : &Jp;
		Sound = FindSound(*File);
	}
	if (!Sound)
		return;
	Voice->Stop();
	Voice->SetSound(Sound);
	Voice->SetVolumeMultiplier(Volume);
	Voice->Play();
	OnSound.Broadcast(TEXT("voice"), *File, Volume);
	UE_LOG(LogMishi, Verbose, TEXT("voice play %s lang=%d file=%s"), *PartName, VoiceLanguage, **File);
}

void AMishiCouple::SetSfx(bool bOn)
{
	bSfx = bOn;
	if (!bSfx)
	{
		Sfx->Stop();
		SfxFile.Reset();
		OnSound.Broadcast(TEXT("sfx"), FString(), 0.f);
	}
	else if (const FMishiPart* P = PartNow())
		ApplySfx(P->Name);
}

void AMishiCouple::ApplySfx(const FString& PartName)
{
	// as the game: the phaseNN_k node of the part pk plays, the others are off; a transition part keeps what plays
	if (!PartName.StartsWith(TEXT("p")) || !PartName.Mid(1).IsNumeric())
		return;
	const FMishiSfx* X = Data.Sfx.FindByPredicate([&PartName](const FMishiSfx& S) { return S.Part == PartName; });
	USoundBase* Sound = X && bSfx ? FindSound(X->File) : nullptr;
	if (!Sound)
	{
		Sfx->Stop();
		SfxFile.Reset();
		OnSound.Broadcast(TEXT("sfx"), FString(), 0.f);
		return;
	}
	// the loop that already plays goes on (by its file: without a sound device nothing "is playing")
	if (SfxFile == X->File)
		return;
	Sfx->Stop();
	Sfx->SetSound(Sound);
	Sfx->SetVolumeMultiplier(X->Volume * SfxVolume);
	Sfx->Play();
	SfxFile = X->File;
	SfxVolumeNow = X->Volume * SfxVolume;
	OnSound.Broadcast(TEXT("sfx"), X->File, SfxVolumeNow);
}

void AMishiCouple::ResetAutoTimer()
{
	if (Data.Phases.IsValidIndex(PhaseNow))
		AutoTimer = FMath::FRandRange(Data.Phases[PhaseNow].TimerMin, Data.Phases[PhaseNow].TimerMax);
}

void AMishiCouple::ApplyShapes()
{
	const FMishiPart* P = PartNow();
	const FMishiShapeTrack* Track = P ? Data.Tracks.Find(P->Name) : nullptr;
	if (!Track)
		return;
	for (const TPair<FString, TArray<float>>& Kv : Track->Shapes)
		Her->SetMorphTarget(FName(*Kv.Key), Track->Sample(Kv.Value, PartTime, P->bLoop) / 100.f, false);
}

FVector AMishiCouple::UnityToWorld(const FVector& P) const
{
	// (from where the couple was placed: the camera's orbit does not jump with a unit's dash)
	return Home().TransformPosition(MishiSpace::Position(P));
}

FVector AMishiCouple::UnityDirToWorld(const FVector& D) const
{
	return Home().TransformVectorNoScale(MishiSpace::Direction(D));
}

void AMishiCouple::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	StepHitStop();
	StepGhosts(DeltaSeconds);
	const FMishiPart* P = PartNow();
	if (!bReady || !P)
		return;
	const float Dt = DeltaSeconds * FMath::Max(P->Speed, 0.f);
	PartTime += Dt;
	if (UMishiAnimInstance* A = Player(Her))
		A->Advance(Dt);
	if (UMishiAnimInstance* A = Player(His))
		A->Advance(Dt);
	StepSkin(DeltaSeconds);
	// the narration: a line every few seconds, in the scene's order, the last one kept
	LineTimer += DeltaSeconds;
	if (LineTimer >= SubtitleSeconds && LineIndex < Data.Lines.Num() - 1)
	{
		LineTimer = 0.f;
		++LineIndex;
	}
	const float Length = P->Duration > 0.f ? P->Duration : 1.f;
	if (P->bLoop && PartTime >= Length)
	{
		PartTime = FMath::Fmod(PartTime, Length);
		CueIndex = 0;
		PlayVoice(P->Name);                   // a loop's line again with the loop
	}
	FireCues();
	StepMove(Dt);
	StepFx(DeltaSeconds);
	StepAura(DeltaSeconds);
	if (UMishiAnimInstance* A = Player(Her))
		A->bSpringsOn = bSprings;
	ApplyShapes();
	if (!P->bLoop && !P->Next.IsEmpty() && PartTime >= Length * P->ExitTime)
	{
		Enter(P->Next, P->Blend);
		return;
	}
	if (Data.Auto.Num() > 0)
	{
		// a showcase: the auto mode goes round the slice's list of buttons, staying in each loop its own time
		if (bAuto && P->bLoop)
		{
			AutoTimer -= DeltaSeconds;
			if (AutoTimer <= 0.f)
			{
				AutoIndex = (AutoIndex + 1) % Data.Auto.Num();
				GoPhase(Data.Auto[AutoIndex]);
			}
		}
	}
	else if (bAuto && P->bLoop && P->Phase >= 0 && P->Phase < Data.Phases.Num() - 1)
	{
		AutoTimer -= DeltaSeconds;
		if (AutoTimer <= 0.f)
			GoPhase(P->Phase + 1);
	}
}

void AMishiCouple::FireCues()
{
	const FMishiPart* P = PartNow();
	const TArray<FMishiCue>* List = P ? Data.Cues.Find(P->Name) : nullptr;
	if (!List)
		return;
	while (CueIndex < List->Num() && (*List)[CueIndex].Time <= PartTime)
	{
		const FMishiCue& C = (*List)[CueIndex++];
		if (C.Kind == 0)
		{
			USoundBase* S = bSfx ? FindSound(C.File) : nullptr;
			if (S)
			{
				UGameplayStatics::PlaySound2D(this, S, C.Volume * SfxVolume);
				OnSound.Broadcast(TEXT("shot"), C.File, C.Volume * SfxVolume);      // plays to its end, whatever follows
			}
		}
		else if (C.Kind == 1)
			PlayLine(P->Name, C.Jp, C.En, C.Volume);
		else if (C.Kind == 2)
			OnShake.Broadcast(C.Amplitude, C.Duration, C.Frequency);
		else if (C.Kind == 4 && bHome)
			StartMove(MoveGoal(C), C.Duration);       // the unit's own way across the stage
		else if (C.Kind == 5)
			OnCamera.Broadcast(C.Duration, C.Fov, C.Pos, C.Rot);
		else if (C.Kind == 6 && bFx)
			Fx.Play(C.Action, PartTime - C.Time, FxMesh, FxMaterials);      // they run on by themselves, past the part's end
		else if (C.Kind == 7 && bHitFx)
			StartHitStop(C.Duration, C.Amplitude);
		else if (C.Kind == 8 && bHitFx)
			OnPulse.Broadcast(FMath::Clamp(C.Amplitude, 0.f, 1.f), FMath::Max(C.Duration, 0.05f));
		else if (C.Kind == 10 && bHitFx && HitSparks)
		{
			// the hit's place: the unit's space (Unity) -> the world, as the baked effects place theirs (FMishiFx::Draw)
			const FVector At = Home().TransformPosition(FVector(-C.Pos.X, C.Pos.Z, C.Pos.Y) * 100.0);
			if (UNiagaraComponent* N = UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, HitSparks, At, FRotator::ZeroRotator, FVector(1.0),
				true, true, ENCPoolMethod::AutoRelease))
				N->SetVariableLinearColor(TEXT("User.Tint"), C.Colour * FMath::Max(C.Amplitude, 0.f));
		}
		else if (C.Kind == 9 && bHitFx)
		{
			GhostEmitLeft = C.Duration;
			GhostEvery = FMath::Max(C.Frequency, 0.02f);
			GhostLife = FMath::Max(C.Radius, 0.05f);
			GhostColour = C.Colour;
			GhostTimer = 0.f;
		}
	}
}

void AMishiCouple::StartHitStop(float RealSeconds, float Speed)
{
	// The world's clock nearly stops - her clips, the effects, the camera's shake - for a moment of real time; Tick (on the
	// stopped clock) lets it go again by the wall clock.
	if (UWorld* W = GetWorld())
	{
		UGameplayStatics::SetGlobalTimeDilation(W, FMath::Clamp(Speed, 0.01f, 1.f));
		HitStopUntil = FPlatformTime::Seconds() + FMath::Clamp(RealSeconds, 0.f, 0.3f);
	}
}

void AMishiCouple::StepHitStop()
{
	if (HitStopUntil > 0.0 && FPlatformTime::Seconds() >= HitStopUntil)
	{
		HitStopUntil = 0.0;
		if (UWorld* W = GetWorld())
			UGameplayStatics::SetGlobalTimeDilation(W, 1.f);
	}
}

void AMishiCouple::LeaveGhost()
{
	// the body she shows: her own, or the outfit that follows hers bone by bone
	const bool bDressed = Dress && Dress->IsVisible() && Dress->GetSkinnedAsset();
	USkinnedMeshComponent* Source = bDressed ? static_cast<USkinnedMeshComponent*>(Dress) : static_cast<USkinnedMeshComponent*>(Her);
	if (!Source || !Source->GetSkinnedAsset() || !GhostMaterial)
		return;
	int32 Use = GhostNext;
	if (Ghosts.Num() < 8)
	{
		Use = Ghosts.Num();
		FGhost G;
		G.Mesh = NewObject<UPoseableMeshComponent>(this, NAME_None, RF_Transient);
		G.Mesh->SetupAttachment(Origin);
		G.Mesh->SetUsingAbsoluteLocation(true);
		G.Mesh->SetUsingAbsoluteRotation(true);
		G.Mesh->SetUsingAbsoluteScale(true);
		G.Mesh->SetCastShadow(false);
		G.Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		G.Mesh->bAffectDynamicIndirectLighting = false;
		G.Mesh->SetVisibleInRayTracing(false);
		G.Mesh->RegisterComponent();
		G.Mesh->SetVisibility(false);
		GhostMeshes.Add(G.Mesh);
		Ghosts.Add(G);
	}
	FGhost& G = Ghosts[Use];
	GhostNext = (Use + 1) % 8;
	if (G.Mesh->GetSkinnedAsset() != Source->GetSkinnedAsset())
	{
		G.Mesh->SetSkinnedAssetAndUpdate(Source->GetSkinnedAsset());
		G.Mids.Reset();
		for (int32 S = 0; S < G.Mesh->GetNumMaterials(); ++S)
		{
			UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(GhostMaterial, this);
			G.Mesh->SetMaterial(S, M);
			G.Mids.Add(M);
		}
	}
	if (bDressed)
	{
		G.Mesh->BoneSpaceTransforms = Dress->BoneSpaceTransforms;
		G.Mesh->MarkRefreshTransformDirty();
	}
	else
		G.Mesh->CopyPoseFromSkeletalComponent(Her);
	G.Mesh->SetWorldTransform(Source->GetComponentTransform());
	G.Mesh->SetVisibility(true);
	G.Age = 0.f;
	G.Life = GhostLife;
	for (UMaterialInstanceDynamic* M : G.Mids)
		M->SetVectorParameterValue(TEXT("Colour"), GhostColour);
}

void AMishiCouple::StepGhosts(float DeltaSeconds)
{
	if (GhostEmitLeft > 0.f && bHitFx && bReady)
	{
		GhostEmitLeft -= DeltaSeconds;
		GhostTimer -= DeltaSeconds;
		if (GhostTimer <= 0.f)
		{
			GhostTimer += GhostEvery;
			LeaveGhost();
		}
	}
	for (FGhost& G : Ghosts)
	{
		if (!G.Mesh || !G.Mesh->IsVisible())
			continue;
		G.Age += DeltaSeconds;
		const float Left = G.Life > 0.f ? 1.f - G.Age / G.Life : 0.f;
		if (Left <= 0.f || !bHitFx)
		{
			G.Mesh->SetVisibility(false);
			continue;
		}
		for (UMaterialInstanceDynamic* M : G.Mids)
			M->SetScalarParameterValue(TEXT("Opacity"), Left * Left);
	}
}

void AMishiCouple::SetFxHidden(bool bOut)
{
	if (FxMesh)
		FxMesh->SetVisibility(!bOut);
	if (AuraMesh)
		AuraMesh->SetVisibility(!bOut);
	if (bOut)
	{
		FxLightsHidden.Init(false, FxLights.Num());
		for (int32 I = 0; I < FxLights.Num(); ++I)
			if (FxLights[I] && FxLights[I]->IsVisible())
			{
				FxLightsHidden[I] = true;
				FxLights[I]->SetVisibility(false);
			}
	}
	else
	{
		for (int32 I = 0; I < FxLights.Num() && I < FxLightsHidden.Num(); ++I)
			if (FxLights[I] && FxLightsHidden[I])
				FxLights[I]->SetVisibility(true);
		FxLightsHidden.Reset();
	}
}

void AMishiCouple::StepFx(float DeltaSeconds)
{
	Fx.Warm(FxMesh);
	if (!Fx.IsPlaying())
		return;
	TArray<UPointLightComponent*> LightList;
	for (const TObjectPtr<UPointLightComponent>& L : FxLights)
		LightList.Add(L);
	if (!bFx)
	{
		Fx.Stop(FxMesh, LightList);
		return;
	}
	FVector CamPos;
	FRotator CamRot;
	CameraNow(CamPos, CamRot);
	Fx.Step(DeltaSeconds, FxMesh, LightList, Home(), CamPos, CamRot);
}

void AMishiCouple::CameraNow(FVector& OutPos, FRotator& OutRot) const
{
	// what faces the camera is turned to where it stood last frame (this actor ticks before it)
	OutPos = GetActorLocation() - GetActorForwardVector() * 300.0;
	OutRot = GetActorRotation();
	if (const APlayerCameraManager* CM = UGameplayStatics::GetPlayerCameraManager(this, 0))
	{
		OutPos = CM->GetCameraLocation();
		OutRot = CM->GetCameraRotation();
	}
}

void AMishiCouple::StepAura(float DeltaSeconds)
{
	if (!HasAura() || !AuraMesh)
		return;
	// where it burns: on the parts the slice names (1: battle, as the game has it), or on all but those she is down in (2)
	const FMishiPart* P = PartNow();
	const bool bWanted = P && AuraMode > 0 && (AuraMode == 1 ? Data.AuraParts.Contains(P->Name) : !Data.AuraNever.Contains(P->Name));
	AuraFade = FMath::Clamp(AuraFade + (bWanted ? 1.f : -1.f) * DeltaSeconds / 0.4f, 0.f, 1.f);
	const TArray<UPointLightComponent*> NoLights;
	if (AuraFade <= 0.f)
	{
		if (Aura.IsPlaying())
			Aura.Stop(AuraMesh, NoLights);
		bAuraPlaced = false;
		return;
	}
	if (!Aura.IsPlaying())
		Aura.Play(Data.AuraAction, 0.f, AuraMesh, FxMaterials);
	// The game hangs it on the unit's pivot.  Her clips carry her metres away from that - 2.3 m at the super's finish - and
	// the flames would burn on where she no longer stands.  So it stays under her hips, on the ground the unit stands on;
	// softly: the sway of her hips is not the fire's.
	FVector Under = GetActorLocation();
	if (Her && !Data.AuraFollow.IsNone() && Her->GetBoneIndex(Data.AuraFollow) != INDEX_NONE)
	{
		const FVector Hips = Her->GetBoneLocation(Data.AuraFollow);
		Under.X = Hips.X;
		Under.Y = Hips.Y;
	}
	AuraAt = bAuraPlaced ? FMath::Lerp(AuraAt, Under, 1.0 - FMath::Exp(-double(DeltaSeconds) / 0.1)) : Under;
	bAuraPlaced = true;
	FTransform At = GetActorTransform();
	At.SetLocation(AuraAt);
	FVector CamPos;
	FRotator CamRot;
	CameraNow(CamPos, CamRot);
	Aura.Fade = AuraFade;
	Aura.Step(DeltaSeconds, AuraMesh, NoLights, At, CamPos, CamRot);
}
