// Mouse and keys of the eros mode (as in the Unity version: left drag turns, right drag pans, wheel zooms, middle click / Home
// resets; 1-4 phases, Space auto, V voice language, M him, H the panel) and the Slate panel over the view.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "MishiPlayerController.generated.h"

class AMishiCouple;
class AMishiCameraPawn;
class SMishiHud;

UCLASS()
class MISHIUE_API AMishiPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	/** The picture's upscaler: 0 the engine's TSR at full size, 1 DLAA, 2 DLSS quality, 3 balanced, 4 performance.  1-4 are
	    NVIDIA's DLSS (Plugins/DLSS - optional, Tools/install_dlss.py): without the plugin or a card that can, 0 stays.
	    The game starts with 1 where DLSS is there, with 0 where it is not. */
	void SetUpscale(int32 Mode);
	int32 GetUpscale() const { return Upscale; }
	/** DLSS ray reconstruction: one trained denoiser for Lumen's reflections and the shadows instead of the engine's own
	    (only with DLSS on: it runs in the same pass). */
	void SetRayReconstruction(bool bOn);
	bool GetRayReconstruction() const { return bRayReconstruction; }
	static bool HasDLSS();
	static bool HasRayReconstruction();
	/** tsr, dlaa, quality, balanced, performance -> 0..4 (INDEX_NONE: none of them). */
	static int32 UpscaleByName(const FString& Name);
	/** "TSR", "DLAA + RR", "DLSS quality" ...: what the picture is made with now. */
	FString PictureName() const;

	AMishiPlayerController();

	AMishiCouple* GetCouple() const { return Couple.Get(); }
	AMishiCameraPawn* GetCam() const;
	void ToggleHud();
	/** "Only the people" (user 11-29: "加一个隐藏场景只看人的按钮"; key O): the stage or room is hidden - its meshes and its
	    haze - and a studio backdrop stands behind them, a grey that gets lighter upwards and looks the same in every scene's
	    exposure.  Their light stays what the scene gives: the lamps stay on, and the sky light still captures the scene's
	    own sky, which is left in place behind the backdrop (only "Is Sky" materials are in that capture, the backdrop is not). */
	void SetSceneHidden(bool bHide);
	bool IsSceneHidden() const { return bSceneHidden; }
	/** The same from the console or a shot list's "cmd": MishiOnlyPeople 1 / 0. */
	UFUNCTION(Exec)
	void MishiOnlyPeople(int32 On = 1) { SetSceneHidden(On != 0); }

	/** A battle scene's stage (user 11-29: "24周年庆和26周年庆的两个场景都复刻下来吧，让战斗场面可以换这几个场景"; panel 场地, key L):
	    0 = the scene's own, 1.. = the stages imported alone (Content/Mishi/Maps/stage_<id>: Tools/make_showcase.py --stage +
	    import_slice.py; their stand point is the level's origin).  Another stage is streamed in at the couple's home, and the
	    scene's own - its meshes, lights, sky light, haze and post volume - is put away until it comes back: she is lit as that
	    stage lights its fighter. */
	void SetStage(int32 Index);
	int32 GetStage() const { return StageIndex; }
	int32 StageCount();
	FString StageLabel(int32 Index) const;
	/** The same from the console or a shot list's "cmd": MishiStage 0 / 1 / 2 ... */
	UFUNCTION(Exec)
	void MishiStage(int32 Index = 1) { SetStage(Index); }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void PlayerTick(float DeltaTime) override;

private:
	TSharedPtr<SMishiHud> Hud;
	TWeakObjectPtr<AMishiCouple> Couple;
	FVector2D LastCursor = FVector2D::ZeroVector;
	bool bHadCursor = false;
	bool bHudShown = true;
	bool bSceneHidden = false;
	TArray<TWeakObjectPtr<AActor>> HiddenScene;     // what "only the people" hid, to show again
	TArray<bool> HiddenSceneCollided;               // ... and whether each had collision (the camera's wall check)
	TWeakObjectPtr<AActor> Backdrop;

	struct FStage { FString Id, Map; float Yaw = 0.f; };
	/** Pixels the cursor went with the middle button down: a click (a few) resets the view, a drag turns it. */
	float MiddleTravel = 0.f;
	TArray<FStage> Stages;                          // the stages there are a level of (found once)
	bool bStagesFound = false;
	int32 StageIndex = 0;
	TWeakObjectPtr<class ULevelStreamingDynamic> StageLevel;
	TArray<TWeakObjectPtr<AActor>> OwnStage;        // the scene's own stage while another stands in
	TArray<bool> OwnStageCollided;
	bool bHideOwnWhenShown = false;                 // the scene's own stage goes when the streamed one is visible
	void ShowOwnStage(bool bShow);

	float Axis(const FKey& Minus1, const FKey& Minus2, const FKey& Plus1, const FKey& Plus2) const;

	// -MishiShots=<file.json> -MishiShotsDir=<dir>: look-dev stills.  Each shot presses a phase button (or none), sets a view - round
	// the rig's target or round a bone of hers - lets the scene run for some seconds and saves one frame <dir>/<name>.png; then quit.
	// A shot whose name starts with "_" takes no picture: it only moves the scene on (a phase button and its transition).
	// A shot with "hold" or "pt" makes a still of one held pose: the bodies and the camera stop, the renderer settles (hold, in
	// seconds) or the path tracer adds its samples (pt, samples a pixel: ray tracing must be on in the project), then the picture.
	// With -MishiTour every frame of every shot is saved instead (<dir>/frame_00000.bmp ...): the same list is a film, cut by cut
	// (Tools/ue.ps1 tour runs it with -benchmark -fps=30, so 30 frames are a second of the scene).
	struct FShot
	{
		FString Name;
		int32 Phase = -1;
		float Seconds = 2.f;
		float YawOffset = 0.f;            // degrees from the game's own yaw
		float Y = -1.f;                   // orbit height 0..1 (< 0: the game's own)
		float ZoomScale = 1.f;            // x the game's own zoom
		FString Bone;                     // orbit round this bone of hers (empty: the rig's target)
		FVector BoneOffset = FVector::ZeroVector;   // cm, world axes, added to the bone's place
		FVector BoneOffsetLocal = FVector::ZeroVector;   // cm, in the bone's own axes
		float Fov = 0.f;                  // vertical degrees (0: the game's)
		bool bFrom = false;               // the camera along a direction of the bone's own axes instead of on the orbit
		FVector From = FVector::ZeroVector;   // that direction, in the bone's space (the bone's turning is followed slowly)
		bool bUp = false;                 // the picture's up along a direction of the bone's own axes instead of the world's
		FVector Up = FVector::UpVector;   // ([1, 0, 0] on the head bone: her face upright in the picture however she lies)
		float Distance = 60.f;            // cm from the bone
		float Band = 0.f;                 // "band": cm the bone view's target may follow the bone up or down from where the shot
		                                  // started (0: all the way).  A leap of three metres leaves a close view behind it,
		                                  // looking at the sky; with a band she leaves the frame at the top and comes back
		FString Command;                  // a console command run when the shot starts (look-dev experiments)
		float Drift = 0.f;                // degrees a second the orbit turns during the shot (a film's slow move)
		float Rise = 0.f;                 // orbit height a second
		float Dolly = 0.f;                // the orbit's zoom changes by this share of itself a second (negative: moves in)
		float Push = 0.f;                 // cm a second a bone shot's camera moves in (negative) or out
		float At = -1.f;                  // seconds into the part at which the shot starts (< 0: the scene just runs on)
		int32 HisStyle = -1;              // 0 skin, 1 silhouette, 2 hidden (< 0: as it is)
		float Delay = 0.f;                // "delay": seconds into the shot at which its "phase" is pressed.  A film's pass shows her
		                                  // stance first and then the action in ONE shot (a second shot of the same view would be
		                                  // a second cut: the picture's temporal history thrown away in a calm frame)
		float Shake = -1.f;               // "shake": the camera's shake at this share of the game's from this shot on (< 0: as it is)
		float Hold = 0.f;                 // a still of a held pose: the scene stops for this many seconds before the picture
		                                  // (Lumen and the temporal upscaler settle on a picture that no longer moves)
		int32 PathTrace = 0;              // a path-traced still: the pose is held and the path tracer adds this many samples a pixel
		float PathTraceEv = 0.3f;         // stops of exposure added while it does: the path tracer's fog dims the light on its way
		                                  // (the rasterizer's only adds its glow), its picture is about that much darker
		bool bHud = false;
		bool bHideHim = false;
		bool bHideHer = false;                // "hide_her": him alone (looking at his hands, his wrists)
		bool bSkillCam = false;       // "skill_cam": the game's own camera has the shot while the skill's timeline runs one
		int32 Outfit = -1;                // "outfit": her outfit from this shot on (the slice's list; -1: as it is)
		int32 Springs = -1, Fx = -1;  // "springs" / "fx": the bone cloth / the skills' effects on or off from this shot on (-1: as it is)
		int32 Sweat = -1;             // "sweat": the sweat switch (key G) on or off from this shot on (-1: as it is); a held "wet" goes before it
		int32 Aura = -1;              // "aura": the buff's aura from this shot on - 0 off, 1 in battle, 2 on every part (-1: as it is)
		int32 CloseUp = -1;           // "closeup": the orbit rides on her face (1) or chest (2) from this shot on, 0 the game's orbit (-1: as it is)
		int32 Skin = -1;              // "skin": which skin from this shot on - 2 with the pack's maps, 1 the tiled relief, 0 the game's (-1: as it is)
		float Wet = -2.f;             // "wet" / "flush": sweat and blush held at this level (0 - 1) from this shot on, whatever the
		float Flush = -2.f;           // phase; -1 gives them back to the phase (-2: as it is)
		FString Upscale;              // "upscale": the picture's upscaler from this shot on (tsr, dlaa, quality, balanced, performance)
		int32 RayReconstruction = -1; // "rr": DLSS ray reconstruction on or off from this shot on (-1: as it is)
		int32 Series = 0;             // "series": with "hold", this many frames of the held pose are saved (<name>_00.png ...) - what
		                              // differs between them is the renderer's own unrest (Tools/still_noise.py)
	};
	/** How long a shot took: the scene's clock runs at 30 steps a second in a capture, the frames come as fast as they are
	    rendered - Tools/ue.ps1 bench reads the frame rates of the upscalers from it (timing.json beside the pictures). */
	struct FShotTime
	{
		FString Name, Picture;
		int32 Frames = 0;
		double Seconds = 0.0;
		double GameMs = 0.0, RenderMs = 0.0, RhiMs = 0.0, GpuMs = 0.0;    // a frame's share of each thread and of the card, on average
		TArray<float> FrameMs;            // every frame's own time: on a machine that is doing other things too, the undisturbed
		                                  // frames are still there to be read (Tools/bench_table.py)
	};
	struct FSoundMark
	{
		int32 Frame = 0;
		FString Kind, File;
		float Volume = 1.f;
	};
	TArray<FShot> Shots;
	bool bShots = false;
	int32 Upscale = 0;
	bool bRayReconstruction = false;
	int32 ShotIndex = -1;
	float ShotClock = 0.f;
	float ShotY = 0.5f, ShotZoom = 1.f;
	bool bShotStart = false;
	bool bPhasePending = false;                // the shot's "phase" waits for its "delay"
	FVector ShotAt = FVector::ZeroVector;      // a bone shot looks here: the bone's place, followed softly
	double ShotBaseZ = 0.0;                    // ... and its height when the shot started (the band's middle)
	FVector ShotDir = FVector::ForwardVector;  // from there to the camera, and the picture's up: the bone's axes in the world,
	FVector ShotUp = FVector::UpVector;        // followed slowly (the camera does not swing with every nod of a head)
	int32 ShotQuitFrames = 0;
	int32 ShotWaitFrames = 0, ShotReadyFrames = 0;   // waiting for shaders and assets to be built before the first shot
	int32 StillStage = 0;                 // 0 none, 1 the scene is held for a still, 2 its picture is taken
	int32 StillFrames = 0;                // frames left until the picture
	bool bStillPathTraced = false;
	float StillPercent = 0.f;               // what a path-traced still put aside: the share of the picture rendered,
	int32 StillKeep = -1;                   // and how soon the DLSS plugin throws an idle network away
	int32 StillSeries = 0;                  // frames of a held pose still to be saved
	TArray<FShotTime> ShotTimes;
	double ShotRealStart = 0.0;
	int32 ShotFrameCount = 0;
	double ShotGameMs = 0.0, ShotRenderMs = 0.0, ShotRhiMs = 0.0, ShotGpuMs = 0.0;
	double ShotLastFrame = 0.0;
	TArray<float> ShotFrameMs;
	void CountFrame();
	void WriteTiming() const;
	void BeginStill(const FShot& S);
	void EndStill();
	void HoldScene(bool bHold);
	bool bRecordAll = false;
	int32 RecordFrame = 0;
	FString ShotsDir;
	TArray<FSoundMark> SoundMarks;        // -MishiTour: what sounded when, written to <dir>/timeline.json with the shots' first frames
	TArray<int32> ShotFrames;
	FDelegateHandle SoundHandle;
	void WriteTimeline() const;
	void StartShots(const FString& File);
	void StepShots(float DeltaTime);
};
