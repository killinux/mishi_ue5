#include "MishiSky.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "MishiUE.h"

namespace
{
	// A time of day.  Angles in degrees; the sun's azimuth is counted from where the scene's own sun stood (so "noon" lights
	// her as the stage's look-dev did, only higher), lux as a multiple of that sun's.  A low sun goes through ~40 times more
	// air: the atmosphere reddens and dims it by itself (an atmosphere light's illuminance is the transmittance times its
	// own), so its own scale is raised rather than its colour painted.  Exposure: stops over the scene's own bias.
	struct FTimeOfDay
	{
		const TCHAR* Label;
		float SunElevation, SunAzimuth, SunScale;
		float MoonElevation, MoonAzimuth, MoonScale;
		float Exposure;
		float Coverage;                   // the engine cloud material's Cloud_GlobalCoverage (its default -0.2: a wisp or two on the
		                                  // horizon; 0 scattered cumulus; 0.05 going grey; 0.15 overcast - 12-12 tests)
		float Stars;                      // what the screen shows of them (the material undoes the exposure)
		float Fill;                       // the camera's fill on the bodies, after it is taken down by the exposure
		float SkyLuminance;               // SkyAtmosphere's SkyLuminanceFactor: the physical sky over a 5.5 lux sun was 2.5 x
		                                  // darker than the stage's painted one (a navy noon) - and its sky light with it
	};
	const FTimeOfDay Times[AMishiSky::NumModes] = {
		{TEXT("原版"), 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, -0.2f, 0.f, 1.f, 1.f},              // yuan ban - the scene's own (not used)
		{TEXT("清晨"), 8.f, 75.f, 1.6f, 0.f, 0.f, 0.f, 1.2f, 0.f, 0.f, 0.8f, 2.5f},            // qing chen - dawn
		{TEXT("正午"), 55.f, 0.f, 1.0f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 1.f, 2.5f},              // zheng wu - noon
		{TEXT("黄昏"), 3.5f, 165.f, 2.0f, 0.f, 0.f, 0.f, 1.2f, 0.f, 0.f, 0.7f, 2.5f},          // huang hun - dusk: the sun behind her
		{TEXT("夜晚"), -20.f, 0.f, 0.f, 38.f, -40.f, 0.04f, 3.5f, 0.f, 0.7f, 0.35f, 2.5f},     // ye wan - night: the moon
	};

	// the planet's top this far below her (over the parapet the view goes down 2 km of air to a ground that reads as a far
	// sea), the cloud layer from ... to ... above it (km): 0.8 km to 2.3 km above her - cumulus over the roof, under the sun
	// at dawn and dusk.  (A sea of clouds below the roof was the first idea: the roof itself hides the view down in nearly
	// every shot of her, and the clouds were never seen - 12-12 tests, out/stills/a08_s01_skyc.)
	constexpr float GroundBelowKm = 2.0f;
	constexpr float CloudBottomKm = 2.8f;
	constexpr float CloudHeightKm = 1.5f;

	FRotator LightFrom(float ElevationDeg, float AzimuthDeg)
	{
		// a directional light shines along its X: from the sun towards the scene
		return FRotator(-ElevationDeg, AzimuthDeg + 180.f, 0.f);
	}
}

AMishiSky::AMishiSky()
{
	PrimaryActorTick.bCanEverTick = false;
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Movable);
	RootComponent = Root;
}

FString AMishiSky::ModeLabel(int32 InMode)
{
	return Times[FMath::Clamp(InMode, 0, NumModes - 1)].Label;
}

void AMishiSky::Build(const FTransform& Home)
{
	if (bBuilt)
		return;
	bBuilt = true;
	SetActorLocation(Home.GetLocation());

	Atmosphere = NewObject<USkyAtmosphereComponent>(this, TEXT("Atmosphere"));
	Atmosphere->SetupAttachment(RootComponent);
	// (the planet's top well below the roof: over the parapet the view goes down through the clouds, not onto a ground
	// at the stage's own height)
	Atmosphere->TransformMode = ESkyAtmosphereTransformMode::PlanetTopAtComponentTransform;
	Atmosphere->SetRelativeLocation(FVector(0.0, 0.0, -GroundBelowKm * 100000.0));
	Atmosphere->RegisterComponent();

	Clouds = NewObject<UVolumetricCloudComponent>(this, TEXT("Clouds"));
	Clouds->SetupAttachment(RootComponent);
	Clouds->SetLayerBottomAltitude(CloudBottomKm);
	Clouds->SetLayerHeight(CloudHeightKm);
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Mishi/Sky/MI_Mishi_Clouds.MI_Mishi_Clouds")))
	{
		CloudMaterial = UMaterialInstanceDynamic::Create(M, this);
		Clouds->SetMaterial(CloudMaterial);
	}
	else
		UE_LOG(LogMishi, Warning, TEXT("sky: no /Game/Mishi/Sky/MI_Mishi_Clouds (Tools/mishi_look.py ensure_sky_assets) - no clouds"));
	Clouds->RegisterComponent();

	auto MakeLight = [this](const TCHAR* Name, int32 Index)
	{
		UDirectionalLightComponent* L = NewObject<UDirectionalLightComponent>(this, Name);
		L->SetupAttachment(RootComponent);
		L->SetMobility(EComponentMobility::Movable);
		L->bAtmosphereSunLight = true;
		L->AtmosphereSunLightIndex = Index;
		L->bCastCloudShadows = true;
		L->CastShadows = true;
		L->RegisterComponent();
		return L;
	};
	Sun = MakeLight(TEXT("Sun"), 0);
	Sun->SetForwardShadingPriority(1);
	Moon = MakeLight(TEXT("Moon"), 1);
	Moon->SetUseTemperature(true);
	Moon->SetTemperature(8500.f);           // moonlight reads cold beside lamps

	// stars: the engine's sphere 18 km across round her, additive (the atmosphere is drawn behind it, the stars on top),
	// in no shadow, ray or capture
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* StarMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Mishi/Sky/M_Mishi_Stars.M_Mishi_Stars"));
	if (Sphere && StarMat)
	{
		Stars = NewObject<UStaticMeshComponent>(this, TEXT("Stars"));
		Stars->SetupAttachment(RootComponent);
		Stars->SetMobility(EComponentMobility::Movable);
		Stars->SetStaticMesh(Sphere);
		StarMaterial = UMaterialInstanceDynamic::Create(StarMat, this);
		StarMaterial->SetScalarParameterValue(TEXT("Tiling"), 14.f);       // (6: every star a snowflake)
		Stars->SetMaterial(0, StarMaterial);
		Stars->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Stars->SetCastShadow(false);
		Stars->SetAffectDynamicIndirectLighting(false);
		Stars->SetAffectDistanceFieldLighting(false);
		Stars->SetVisibleInRayTracing(false);
		Stars->bVisibleInRealTimeSkyCaptures = false;
		Stars->bReceivesDecals = false;
		Stars->SetRelativeScale3D(FVector(18000.0));
		Stars->RegisterComponent();
	}
	else
		UE_LOG(LogMishi, Warning, TEXT("sky: no /Game/Mishi/Sky/M_Mishi_Stars - no stars"));
}

void AMishiSky::TakeScene()
{
	UWorld* World = GetWorld();
	if (!World)
		return;
	auto Hide = [this](USceneComponent* C)
	{
		if (C && !HiddenSky.Contains(C))
		{
			HiddenSky.Add(C);
			C->SetHiddenInGame(true);
		}
	};
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* A = *It;
		if (A == this)
			continue;
		if (AStaticMeshActor* M = Cast<AStaticMeshActor>(A))
		{
			// a baked sky: the dome hundreds of metres to kilometres across (scaled 400 / 20000; "only the people"'s studio
			// backdrop is 60)
			if (M->GetActorScale3D().GetMax() >= 100.0)
				Hide(M->GetStaticMeshComponent());
		}
		else if (ADirectionalLight* D = Cast<ADirectionalLight>(A))
		{
			ULightComponent* L = D->GetLightComponent();
			if (!L)
				continue;
			if (!bHaveReference && !A->IsHidden() && L->IsVisible())
			{
				// the sun the stage's look-dev set: ours is measured against it
				bHaveReference = true;
				RefLux = L->Intensity;
				const FVector ToSun = -L->GetForwardVector();
				RefAzimuth = FMath::RadiansToDegrees(FMath::Atan2(ToSun.Y, ToSun.X));
				if (UDirectionalLightComponent* DL = Cast<UDirectionalLightComponent>(L))
					RefAngle = DL->LightSourceAngle;
				RefChannels = L->LightingChannels;
				Sun->SetLightingChannels(RefChannels.bChannel0, RefChannels.bChannel1, RefChannels.bChannel2);
				Moon->SetLightingChannels(RefChannels.bChannel0, RefChannels.bChannel1, RefChannels.bChannel2);
				Sun->SetLightSourceAngle(RefAngle);
				Sun->SetVolumetricScatteringIntensity(L->VolumetricScatteringIntensity);
				Moon->SetVolumetricScatteringIntensity(L->VolumetricScatteringIntensity * 0.5f);
				UE_LOG(LogMishi, Log, TEXT("sky: the scene's sun %.2f lux from azimuth %.0f, %.1f deg wide"), RefLux, RefAzimuth, RefAngle);
			}
			Hide(L);
		}
		else if (AExponentialHeightFog* F = Cast<AExponentialHeightFog>(A))
		{
			UExponentialHeightFogComponent* C = F->GetComponent();
			if (C && !Fogs.ContainsByPredicate([C](const FFogWas& W) { return W.C.Get() == C; }))
				Fogs.Add({C, C->FogDensity, C->FogHeightFalloff, C->FogMaxOpacity, C->FogInscatteringLuminance, C->SkyAtmosphereAmbientContributionColorScale});
		}
		else if (ASkyLight* S = Cast<ASkyLight>(A))
		{
			USkyLightComponent* C = S->GetLightComponent();
			if (C && !SkyLights.ContainsByPredicate([C](const FSkyLightWas& W) { return W.C.Get() == C; }))
				SkyLights.Add({C, C->GetLightColor(), C->Intensity});
		}
		else if (APostProcessVolume* V = Cast<APostProcessVolume>(A))
		{
			if (!Posts.ContainsByPredicate([V](const FPostWas& W) { return W.V.Get() == V; }))
				Posts.Add({V, V->Settings.bOverride_AutoExposureBias != 0, V->Settings.AutoExposureBias});
		}
	}
}

void AMishiSky::GiveBack()
{
	for (const TWeakObjectPtr<USceneComponent>& C : HiddenSky)
		if (C.IsValid())
			C->SetHiddenInGame(false);
	HiddenSky.Reset();
	for (const FFogWas& W : Fogs)
		if (UExponentialHeightFogComponent* C = W.C.Get())
		{
			C->SetFogDensity(W.Density);
			C->SetFogHeightFalloff(W.Falloff);
			C->SetFogMaxOpacity(W.MaxOpacity);
			C->SetFogInscatteringColor(W.Inscatter);
			C->SkyAtmosphereAmbientContributionColorScale = W.AtmosphereScale;
			C->MarkRenderStateDirty();
		}
	Fogs.Reset();
	for (const FSkyLightWas& W : SkyLights)
		if (USkyLightComponent* C = W.C.Get())
		{
			C->SetLightColor(W.Color);
			C->SetIntensity(W.Intensity);
		}
	SkyLights.Reset();
	for (const FPostWas& W : Posts)
		if (APostProcessVolume* V = W.V.Get())
		{
			V->Settings.bOverride_AutoExposureBias = W.bOverride;
			V->Settings.AutoExposureBias = W.Bias;
		}
	Posts.Reset();
}

void AMishiSky::SetLook()
{
	const FTimeOfDay& T = Times[Mode];
	const bool bOn = Mode > 0;
	Atmosphere->SetVisibility(bOn);
	Clouds->SetVisibility(bOn);
	Sun->SetVisibility(bOn && T.SunScale > 0.f);
	Moon->SetVisibility(bOn && T.MoonScale > 0.f);
	if (Stars)
		Stars->SetVisibility(bOn && T.Stars > 0.f);
	if (!bOn)
		return;
	Sun->SetWorldRotation(LightFrom(T.SunElevation, RefAzimuth + T.SunAzimuth));
	Sun->SetIntensity(RefLux * T.SunScale);
	Moon->SetWorldRotation(LightFrom(T.MoonElevation, RefAzimuth + T.MoonAzimuth));
	Moon->SetIntensity(RefLux * T.MoonScale);
	Atmosphere->SetSkyLuminanceFactor(FLinearColor(T.SkyLuminance, T.SkyLuminance, T.SkyLuminance));
	if (CloudMaterial)
	{
		CloudMaterial->SetScalarParameterValue(TEXT("Cloud_GlobalCoverage"), CoverageOverride > -9.f ? CoverageOverride : T.Coverage);
		if (DensityOverride > -9.f)
			CloudMaterial->SetScalarParameterValue(TEXT("Cloud_GlobalDensity"), DensityOverride);
	}
	if (StarMaterial)
		StarMaterial->SetScalarParameterValue(TEXT("Brightness"), T.Stars);
	// the stage's haze: thinner, and coloured by the atmosphere (its ambient light at this time of day) instead of the fixed
	// colour the baked sky was matched with
	for (const FFogWas& W : Fogs)
		if (UExponentialHeightFogComponent* C = W.C.Get())
		{
			C->SetFogDensity(W.Density * FogDensityScale);
			C->SetFogHeightFalloff(FogFalloff >= 0.f ? FogFalloff : W.Falloff);
			C->SetFogMaxOpacity(FogMaxOpacity);
			C->SetFogInscatteringColor(FLinearColor::Black);
			C->SkyAtmosphereAmbientContributionColorScale = FLinearColor::White;
			C->MarkRenderStateDirty();
		}
	// the sky light captures our sky (real-time capture): white, so the sky's own colour is what tints the shade
	for (const FSkyLightWas& W : SkyLights)
		if (USkyLightComponent* C = W.C.Get())
			C->SetLightColor(FLinearColor::White);
	for (const FPostWas& W : Posts)
		if (APostProcessVolume* V = W.V.Get())
		{
			V->Settings.bOverride_AutoExposureBias = true;
			V->Settings.AutoExposureBias = (W.bOverride ? W.Bias : 0.f) + T.Exposure;
		}
}

void AMishiSky::Apply(int32 NewMode, const FTransform& Home)
{
	Mode = FMath::Clamp(NewMode, 0, NumModes - 1);
	if (Mode == 0)
	{
		if (bBuilt)
			SetLook();
		GiveBack();
		UE_LOG(LogMishi, Log, TEXT("sky: the scene's own"));
		return;
	}
	Build(Home);
	TakeScene();
	SetLook();
	UE_LOG(LogMishi, Log, TEXT("sky: %s (sun %.0f deg up, %.2f lux; exposure %+.1f)"), *ModeLabel(Mode), Times[Mode].SunElevation,
		RefLux * Times[Mode].SunScale, Times[Mode].Exposure);
}

float AMishiSky::FillScale() const
{
	if (Mode == 0)
		return 1.f;
	return Times[Mode].Fill * FMath::Exp2(-Times[Mode].Exposure);
}

void AMishiSky::TuneClouds(float BottomKm, float HeightKm, float Coverage, float Density)
{
	if (!bBuilt)
		return;
	if (BottomKm > -9.f)
		Clouds->SetLayerBottomAltitude(BottomKm);
	if (HeightKm > -9.f)
		Clouds->SetLayerHeight(HeightKm);
	CoverageOverride = Coverage;
	DensityOverride = Density;
	SetLook();
	UE_LOG(LogMishi, Log, TEXT("sky: clouds %.2f km + %.2f km, coverage %.2f, density %.4f"), Clouds->LayerBottomAltitude,
		Clouds->LayerHeight, Coverage, Density);
}

void AMishiSky::TuneFog(float DensityScale, float Falloff, float MaxOpacity)
{
	if (DensityScale > -9.f)
		FogDensityScale = DensityScale;
	if (Falloff > -9.f)
		FogFalloff = Falloff;
	if (MaxOpacity > -9.f)
		FogMaxOpacity = MaxOpacity;
	if (bBuilt)
		SetLook();
	UE_LOG(LogMishi, Log, TEXT("sky: fog density x%.2f, falloff %.4f, max opacity %.2f"), FogDensityScale, FogFalloff, FogMaxOpacity);
}

void AMishiSky::Refresh()
{
	if (Mode == 0 || !bBuilt)
		return;
	TakeScene();
	SetLook();
}
