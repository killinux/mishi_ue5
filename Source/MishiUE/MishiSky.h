// Mishi: a sky of Unreal's own over a battle stage - an atmosphere, volumetric clouds over the roof, a sun at four times of day
// and a moon with stars at night (user 12-11: "6" - 动态天空).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Engine/EngineTypes.h"
#include "MishiSky.generated.h"

class USkyAtmosphereComponent;
class UVolumetricCloudComponent;
class UDirectionalLightComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class UExponentialHeightFogComponent;
class USkyLightComponent;
class ULightComponent;
class APostProcessVolume;

/**
 * The battle stages' skies are the game's skybox baked to a picture on a dome 10 km out (Tools/mishi_sky.py): one moment,
 * painted.  This puts Unreal's physical sky in its place - SkyAtmosphere (Rayleigh / Mie scattering: blue at noon, red at a
 * low sun, the haze on the horizon), VolumetricCloud (the engine's own cloud material: cumulus 0.8 - 2.3 km above the roof,
 * lit through by the low sun), a sun and a moon that are the atmosphere's lights, stars - at a time of day (the panel's
 * "天空", key T, a shot's "sky"):
 *
 *   0  the scene's own sky (everything below given back)      2  noon
 *   1  dawn: the sun low on her side                          3  dusk: the sun low behind her
 *                                                             4  night: the moon, stars
 *
 * While one of ours is shown the scene's own sky and sun are hidden at COMPONENT level (bHiddenInGame) - the stage switch and
 * "only the people" hide ACTORS and turn components' visibility off, so the three never undo one another - and its height
 * fog, sky light and post volumes are retuned, each value kept to be given back.  The sun is the scene's own sun moved: its
 * lux, lighting channels and angle are read from it the first time (what the look-dev of every showcase set, LOOK
 * sun_intensity / light_scale), so the people are lit as brightly at noon as the stage's own sun lit them.
 */
UCLASS()
class MISHIUE_API AMishiSky : public AActor
{
	GENERATED_BODY()

public:
	AMishiSky();

	static constexpr int32 NumModes = 5;
	static FString ModeLabel(int32 Mode);

	/** A time of day (0 = the scene's own sky); Home = her stand point (the sky is laid round it). */
	void Apply(int32 NewMode, const FTransform& Home);
	/** A stage streamed in: hide its own sky and sun, retune its haze, sky light and post volume too. */
	void Refresh();
	int32 GetMode() const { return Mode; }
	/** What the camera's fill on the bodies is scaled by: it would rise with the exposure (night is 3.5 stops up) and light her
	 *  like a flash - so it is taken down by as much, and a little more where the time of day is darker. */
	float FillScale() const;
	/** Tuning from the console (AMishiPlayerController::MishiSkyClouds): the cloud layer (km above the planet's top, which is
	 *  2 km below her) and the cloud material's coverage / density; a value below -9 leaves that one as it is. */
	void TuneClouds(float BottomKm, float HeightKm, float Coverage, float Density);
	/** ... and the stage's height fog while a sky of ours is shown: its density x this, its height falloff, its max opacity. */
	void TuneFog(float DensityScale, float Falloff, float MaxOpacity);

private:
	UPROPERTY() TObjectPtr<USkyAtmosphereComponent> Atmosphere;
	UPROPERTY() TObjectPtr<UVolumetricCloudComponent> Clouds;
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Moon;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Stars;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> CloudMaterial;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> StarMaterial;

	int32 Mode = 0;
	bool bBuilt = false;
	float CoverageOverride = -99.f;   // (TuneClouds: below -9 = the time of day's own)
	float DensityOverride = -99.f;
	float FogDensityScale = 0.4f;     // (TuneFog)
	float FogFalloff = -1.f;          // below 0: the fog's own
	float FogMaxOpacity = 1.f;

	// the scene's own sun, read once: what ours is measured against
	bool bHaveReference = false;
	float RefLux = 10.f;
	float RefAzimuth = 0.f;           // degrees: where the scene's sun stands, seen from her
	float RefAngle = 1.f;
	FLightingChannels RefChannels;

	// what was the scene's, to give back
	TArray<TWeakObjectPtr<USceneComponent>> HiddenSky;          // the baked sky domes and the scene's suns
	struct FFogWas { TWeakObjectPtr<UExponentialHeightFogComponent> C; float Density = 0.f, Falloff = 0.f, MaxOpacity = 1.f; FLinearColor Inscatter, AtmosphereScale; };
	TArray<FFogWas> Fogs;
	struct FSkyLightWas { TWeakObjectPtr<USkyLightComponent> C; FLinearColor Color; float Intensity = 1.f; };
	TArray<FSkyLightWas> SkyLights;
	struct FPostWas { TWeakObjectPtr<APostProcessVolume> V; bool bOverride = false; float Bias = 0.f; };
	TArray<FPostWas> Posts;

	void Build(const FTransform& Home);
	void TakeScene();                 // hide / retune what the scene has, record it (once per object)
	void GiveBack();
	void SetLook();                   // our lights, clouds, stars and the retuned scene values for Mode
};
