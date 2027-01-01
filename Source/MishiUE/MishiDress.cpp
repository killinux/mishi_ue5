#include "MishiDress.h"

#include "Engine/SkeletalMesh.h"
#include "Components/SkeletalMeshComponent.h"
#include "Internationalization/Regex.h"
#include "Misc/PackageName.h"
#include "MishiHelperTable.h"

// (1: a bone of hers goes as hers - the battle copy of the nude body has a06's elbow weights, made for her bones' moves;
// 2, this body's own rig over hers, changed nothing to see on the elbow, 12-12)
int32 UMishiDress::HelperMode = 1;

UMishiDress::UMishiDress()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;     // after her clips and bone cloth are worked out
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

// The nearest of the 24 turns that only trade the axes about (signs and order): what tells two bodies' bone axes apart -
// a body exported from Blender has its bones along Y, the ones from Unity along X - and not the poses they were bound in
// (17 degrees of an arm: that part must not be put on, see Follow).
static FQuat SnapToAxes(const FQuat& Q)
{
	auto Nearest = [](const FVector& V, const FVector* Not)
	{
		FVector Best = FVector::ZeroVector;
		double BestDot = -2.0;
		for (int32 A = 0; A < 3; ++A)
			for (double S : {1.0, -1.0})
			{
				FVector C = FVector::ZeroVector;
				C[A] = S;
				if (Not && FMath::Abs(C | *Not) > 0.5)
					continue;
				if ((C | V) > BestDot)
				{
					BestDot = C | V;
					Best = C;
				}
			}
		return Best;
	};
	const FVector X = Nearest(Q.GetAxisX(), nullptr);
	const FVector Y = Nearest(Q.GetAxisY(), &X);
	return FQuat(FMatrix(X, Y, X ^ Y, FVector::ZeroVector)).GetNormalized();
}

static TArray<FTransform> BindPose(const FReferenceSkeleton& R)
{
	TArray<FTransform> Out;
	Out.SetNumUninitialized(R.GetNum());
	for (int32 I = 0; I < R.GetNum(); ++I)
	{
		const int32 P = R.GetParentIndex(I);
		Out[I] = P >= 0 ? R.GetRefBonePose()[I] * Out[P] : R.GetRefBonePose()[I];
	}
	return Out;
}

void UMishiDress::Wear(USkeletalMesh* Mesh, USkeletalMeshComponent* InLeader)
{
	if (Leader.IsValid())
		RemoveTickPrerequisiteComponent(Leader.Get());
	Leader = InLeader;
	LeaderIndex.Reset();
	Driver.Reset();
	bFk.Reset();
	FromDriver.Reset();
	SetSkinnedAssetAndUpdate(Mesh);
	if (!Mesh || !InLeader)
	{
		SetVisibility(false);
		SetComponentTickEnabled(false);
		return;
	}
	AddTickPrerequisiteComponent(InLeader);
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	const int32 Num = Ref.GetNum();
	LeaderIndex.SetNumUninitialized(Num);
	for (int32 I = 0; I < Num; ++I)
		LeaderIndex[I] = InLeader->GetBoneIndex(Ref.GetBoneName(I));
	const TArray<FTransform> Mine = BindPose(Ref);
	const USkeletalMesh* HerMesh = Cast<USkeletalMesh>(InLeader->GetSkinnedAsset());
	const TArray<FTransform> Hers = HerMesh ? BindPose(HerMesh->GetRefSkeleton()) : TArray<FTransform>();
	// The same name is not the same bone.  Only the body's own skeleton is one in every outfit; a skirt, a rope, a shoulder
	// plate, an ankle helper or a weapon's bone of one outfit has a namesake in another that is another thing in another
	// place (12-06, the log of all 65 outfits: skirt_L_01 10 to 35 cm off, shoulder_R turned 145 degrees, AC-ankle 120,
	// Prop1 1.7 m) - and took its turns.  Such a bone, bound far from its namesake (4 cm, or 25 degrees past a trade of
	// axes), is not hers: it goes with its parent as the outfit was made.
	static const FRegexPattern Body(TEXT("^(Bip001-(Pelvis|Spine\\d?|Neck|Head|[LR]-(Clavicle|UpperArm|Forearm|Hand|Finger\\d+|Thigh|Calf|Foot|Toe0))")
		TEXT("|root|pelvis|spine_0\\d|neck_0\\d|head|clavicle_[lr]|(thumb|index|middle|ring|pinky)_0\\d_[lr]|ball_[lr])$"));
	{
		int32 Dropped = 0;
		for (int32 I = 0; I < Num; ++I)
		{
			if (!Hers.IsValidIndex(LeaderIndex[I]))
				continue;
			const FString Name = Ref.GetBoneName(I).ToString();
			if (FRegexMatcher(Body, Name).FindNext())
				continue;
			const FTransform& H = Hers[LeaderIndex[I]];
			const FQuat Raw = (H.GetRotation().Inverse() * Mine[I].GetRotation()).GetNormalized();
			if (FVector::Dist(Mine[I].GetLocation(), H.GetLocation()) > 4.0 || Raw.AngularDistance(SnapToAxes(Raw)) > FMath::DegreesToRadians(25.0))
			{
				UE_LOG(LogTemp, Log, TEXT("MishiDress %s: a namesake only (%.1f cm, %.0f deg past the axes) - not hers"), *Name,
					FVector::Dist(Mine[I].GetLocation(), H.GetLocation()), FMath::RadiansToDegrees(Raw.AngularDistance(SnapToAxes(Raw))));
				LeaderIndex[I] = INDEX_NONE;
				++Dropped;
			}
		}
	}
	BindTurn.SetNumUninitialized(Num);
	for (int32 I = 0; I < Num; ++I)
		BindTurn[I] = Hers.IsValidIndex(LeaderIndex[I])
			? SnapToAxes((Hers[LeaderIndex[I]].GetRotation().Inverse() * Mine[I].GetRotation()).GetNormalized()) : FQuat::Identity;
	// FK class: a bone of hers whose bind is far from hers (more than 4 cm: another body bound in another pose - Fiona's base
	// body, its forearm joint 5.7 cm and its hand 20 cm from her skeleton's) and all below it.  Such a bone takes her bone's
	// turn but stands where its own length puts it under its parent: the body bends at its own joints.  With her joints'
	// places copied instead, the elbows and the hips were torn apart (12-06 "胳膊肘和大腿根的部分有问题").  Bodies of one
	// skeleton (ROE's outfits: a calf 2.4 cm off at most) stay as they were: her places copied.
	bFk.Init(false, Num);
	for (int32 I = 0; I < Num; ++I)
	{
		const int32 P = Ref.GetParentIndex(I);
		if (LeaderIndex[I] == INDEX_NONE || P < 0 || LeaderIndex[P] == INDEX_NONE)
			continue;
		bFk[I] = bFk[P] || FVector::Dist(Mine[I].GetLocation(), Hers[LeaderIndex[I]].GetLocation()) > 4.0;
		// (bound in another pose, a bone's own nearest trade of axes can be the wrong one - a finger 57 degrees off went to
		// a quarter turn its neighbours did not make: far off, the trade of the bone above is taken)
		if (bFk[I] && bFk[P])
		{
			const FQuat Raw = (Hers[LeaderIndex[I]].GetRotation().Inverse() * Mine[I].GetRotation()).GetNormalized();
			if (Raw.AngularDistance(BindTurn[I]) > FMath::DegreesToRadians(25.0))
				BindTurn[I] = BindTurn[P];
		}
	}
	// A bone of hers that is not of the body's skeleton - a helper (the elbow's Point_elbow / muscle_elbow, the shoulder's),
	// a twist bone, a strand of hair - stands where THIS body has it on its parent, and moves on it as hers moves on hers.
	// Copied whole like the skeleton's own bones it was pulled to where her body has it: the nude body's elbow helpers are
	// 3 cm and 13 degrees (the right one 177, a mirrored bone) from a06's, its forearm twist 4.7 degrees round from hers -
	// a bent elbow drawn out to a point, the forearm turned a little (user 12-12: "审音者，衣服隐藏后，胳膊还是有细微差别").
	// The skeleton's own bones stay copied whole: their joints must be where hers are (Follow).
	bHelper.Init(false, Num);
	HerOnParent.SetNum(Num);
	for (int32 I = 0; I < Num; ++I)
	{
		const int32 P = Ref.GetParentIndex(I);
		if (P < 0 || !Hers.IsValidIndex(LeaderIndex[I]) || !Hers.IsValidIndex(LeaderIndex[P]))
			continue;
		if (FRegexMatcher(Body, Ref.GetBoneName(I).ToString()).FindNext())
			continue;
		bHelper[I] = true;
		HerOnParent[I] = Hers[LeaderIndex[I]].GetRelativeTransform(Hers[LeaderIndex[P]]);
	}
	// A bone she has not goes with the bone it twists along, of its parent and its parent's other children of hers.  Its
	// parent is not always that one: Biped hangs the calf twist under the THIGH (a08), and under the thigh the twist stayed
	// straight while the knee bent - a08's greaves are skinned to it ("脚脖子还是不对").  Nor does the bind pose tell them
	// apart: the legs are straight there, thigh and calf lie alike (12-06: the first try by angle kept the calf twist on the
	// thigh).  So: by name first (LCalfTwist -> L Calf, ThighTwist_LT -> L Thigh, ArmTwist_L -> L UpperArm); a helper at a
	// joint with no name of its own (knee_L) halfway between the two bones; anything else with its parent.
	auto Part = [](const FString& BoneName)          // "Bip001-L-Calf" -> "calf"
	{
		FString S = BoneName;
		int32 Dash;
		if (S.FindLastChar(TEXT('-'), Dash))
			S = S.Mid(Dash + 1);
		return S.ToLower();
	};
	auto Stem = [](const FString& BoneName)          // "Bip001-LCalfTwist1" -> "lcalf", "Bip001-ArmTwist_L" -> "arm"
	{
		FString S = BoneName;
		int32 Dash;
		if (S.FindLastChar(TEXT('-'), Dash))
			S = S.Mid(Dash + 1);
		S = S.ToLower();
		const int32 Twist = S.Find(TEXT("twist"));
		return Twist > 0 ? S.Left(Twist) : FString();
	};
	// A twist bone's limb by its name, anywhere in the skeleton: Biped hangs a twist bone under the bone ABOVE its limb - the
	// calf's under the thigh, and a10 / a11 / a12's thigh twist under the SPINE, their upper arm's under the clavicle - so its
	// limb is not always its parent or a sister of it.  Under the spine the thigh twist stood still while the leg moved: a10's
	// boot tops are skinned to it and crumpled (12-06 "探秘者的腿有问题").
	auto TwistLimb = [&Ref, this](const FString& BoneName) -> int32
	{
		FString S = BoneName;
		S.RemoveFromStart(TEXT("Bip001-"));
		const FString Low = S.ToLower();
		if (!Low.Contains(TEXT("twist")))
			return INDEX_NONE;
		TCHAR Side = 0;
		if (S.Len() > 2 && (S[0] == TEXT('L') || S[0] == TEXT('R')) && (S[1] == TEXT('-') || FChar::IsUpper(S[1])))
			Side = S[0];                                             // "L-ForeTwist", "LThighTwist1"
		else if (Low.Contains(TEXT("_l")))
			Side = TEXT('L');                                        // "ThighTwist_LT", "ArmTwist_L"
		else if (Low.Contains(TEXT("_r")))
			Side = TEXT('R');
		const TCHAR* Limb = Low.Contains(TEXT("thigh")) ? TEXT("Thigh") : Low.Contains(TEXT("calf")) ? TEXT("Calf")
			: Low.Contains(TEXT("fore")) ? TEXT("Forearm") : Low.Contains(TEXT("arm")) ? TEXT("UpperArm") : nullptr;
		if (!Side || !Limb)
			return INDEX_NONE;
		const int32 Found = Ref.FindBoneIndex(FName(*FString::Printf(TEXT("Bip001-%c-%s"), Side, Limb)));
		return Found != INDEX_NONE && LeaderIndex[Found] != INDEX_NONE ? Found : INDEX_NONE;
	};
	Driver.SetNumUninitialized(Num);
	Driver2.SetNumUninitialized(Num);
	FromDriver.SetNumUninitialized(Num);
	FromDriver2.SetNumUninitialized(Num);
	for (int32 I = 0; I < Num; ++I)
	{
		Driver[I] = Driver2[I] = INDEX_NONE;
		FromDriver[I] = FromDriver2[I] = Ref.GetRefBonePose()[I];
		const int32 P = Ref.GetParentIndex(I);
		if (LeaderIndex[I] != INDEX_NONE || P < 0)
			continue;
		Driver[I] = P;
		FromDriver[I] = Ref.GetRefBonePose()[I];
		if (LeaderIndex[P] == INDEX_NONE)
			continue;                                     // (under a bone she has not either: with it, as made)
		TArray<int32> Kids;
		for (int32 K = 0; K < Num; ++K)
			if (K != I && Ref.GetParentIndex(K) == P && LeaderIndex[K] != INDEX_NONE)
				Kids.Add(K);
		const FString Name = Ref.GetBoneName(I).ToString().ToLower(), MyStem = Stem(Ref.GetBoneName(I).ToString());
		int32 Best = TwistLimb(Ref.GetBoneName(I).ToString());
		const FString ParentPart = Part(Ref.GetBoneName(P).ToString());
		if (Best != INDEX_NONE)
			;
		else if (Name.Contains(ParentPart) || (!MyStem.IsEmpty() && ParentPart.Contains(MyStem.Right(FMath::Min(MyStem.Len(), 3)))))
			Best = P;
		for (int32 K : Kids)
			if (Best == INDEX_NONE && Name.Contains(Part(Ref.GetBoneName(K).ToString())))
				Best = K;
		if (Best == INDEX_NONE)
			for (int32 K : Kids)
				if (Best == INDEX_NONE && FVector::Dist(Mine[I].GetLocation(), Mine[K].GetLocation()) < 4.0)
				{
					// at the joint: halfway between the bone above and the one below
					Best = P;
					Driver2[I] = K;
					FromDriver2[I] = Mine[I].GetRelativeTransform(Mine[K]);
				}
		if (Best == INDEX_NONE)
			Best = P;          // (not by the bind pose's angles: they put the breasts on the neck, 12-06)
		Driver[I] = Best;
		FromDriver[I] = Mine[I].GetRelativeTransform(Mine[Best]);
	}
	// Helpers this body's own clips move with a joint (Tools/helper_table.py -> <mesh>_helpers beside the mesh): the nude
	// body's elbow muscle turns half the elbow's bend and slides 6 cm round it in the game; by the rules above (between the
	// upper arm and the forearm) it stayed at the joint, and the skin on it drew a bent elbow out to a point (user 12-12:
	// "审音者，衣服隐藏后，胳膊还是有细微差别").  Only a bone she has not: hers moves on her own.
	HelperDriver.Init(INDEX_NONE, Num);
	HelperSamplesIndex.Init(INDEX_NONE, Num);
	HelperSamples.Reset();
	HelperRatio.Init(0.f, Num);
	bHelperOverHers.Init(false, Num);
	{
		const FString Package = FPackageName::ObjectPathToPackageName(Mesh->GetPathName());
		const FString Short = FPackageName::GetShortName(Package) + TEXT("_helpers");
		const FString TablePackage = FPackageName::GetLongPackagePath(Package) / Short;
		// Most outfits have no helper table. Avoid issuing a failed streaming request on each swap.
		const UMishiHelperTable* Table = FPackageName::DoesPackageExist(TablePackage)
			? LoadObject<UMishiHelperTable>(nullptr, *(TablePackage + TEXT(".") + Short)) : nullptr;
		if (Table)
		{
			int32 Used = 0;
			for (const FMishiHelperDriven& H : Table->Helpers)
			{
				const int32 I = Ref.FindBoneIndex(H.Bone), D = Ref.FindBoneIndex(H.Driver);
				if (I == INDEX_NONE || D == INDEX_NONE || H.Samples.Num() < 11 || H.Samples.Num() % 11)
					continue;
				if (Ref.GetParentIndex(I) == INDEX_NONE || Ref.GetParentIndex(D) == INDEX_NONE)
					continue;
				// A bone of hers goes as hers goes - but where a sister joint drives it in this body's own rig, by that rig:
				// the elbow's point turns all of the right elbow's bend in the nude body's clips and 0.8 of it in a06's, and
				// at a06's 116 degrees it fell 23 degrees behind the forearm - the elbow's tip came out pointed.
				const bool bSister = Ref.GetParentIndex(D) == Ref.GetParentIndex(I);
				if (LeaderIndex[I] != INDEX_NONE && !(bSister && bHelper[I]))
					continue;
				HelperDriver[I] = D;
				HelperSamplesIndex[I] = HelperSamples.Add(H.Samples);
				HelperRatio[I] = bSister ? H.Ratio : 0.f;
				bHelperOverHers[I] = LeaderIndex[I] != INDEX_NONE;
				++Used;
				UE_LOG(LogTemp, Log, TEXT("MishiDress %s: moved with %s as this body's own clips move it (%d samples, %.2f of its turn%s)"),
					*H.Bone.ToString(), *H.Driver.ToString(), H.Samples.Num() / 11, HelperRatio[I],
					bHelperOverHers[I] ? TEXT(", over hers") : TEXT(""));
			}
			UE_LOG(LogTemp, Log, TEXT("MishiDress %s: %d of its %d driven helpers"), *Short, Used, Table->Helpers.Num());
		}
	}
	// (what differs from her: in the log once per outfit put on)
	for (int32 I = 0; I < FMath::Min(Num, 4); ++I)
		UE_LOG(LogTemp, Log, TEXT("MishiDress bone %d %s: mine at %s rot %s, hers at %s rot %s"), I, *Ref.GetBoneName(I).ToString(),
			*Mine[I].GetLocation().ToString(), *Mine[I].Rotator().ToString(),
			Hers.IsValidIndex(LeaderIndex[I]) ? *Hers[LeaderIndex[I]].GetLocation().ToString() : TEXT("-"),
			Hers.IsValidIndex(LeaderIndex[I]) ? *Hers[LeaderIndex[I]].Rotator().ToString() : TEXT("-"));
	for (int32 I = 0; I < Num; ++I)
	{
		const FString Name = Ref.GetBoneName(I).ToString();
		if (LeaderIndex[I] != INDEX_NONE)
		{
			const FVector D = Mine[I].GetLocation() - Hers[LeaderIndex[I]].GetLocation();
			const double Deg = FMath::RadiansToDegrees(Hers[LeaderIndex[I]].GetRotation().AngularDistance(Mine[I].GetRotation()));
			if (Deg > 3.0 || D.Size() > 0.5)
				UE_LOG(LogTemp, Log, TEXT("MishiDress %s: bind differs %.1f deg (axes traded: %.0f deg), %.2f cm (%.2f %.2f %.2f)%s"), *Name, Deg,
					FMath::RadiansToDegrees(BindTurn[I].GetAngle()), D.Size(), D.X, D.Y, D.Z,
					bHelper[I] ? TEXT(" - a helper: its own place on its parent, her moves") : bFk[I] ? TEXT(" FK: its own lengths") : TEXT(""));
		}
		else if (Driver[I] >= 0)
			UE_LOG(LogTemp, Log, TEXT("MishiDress %s: not hers, goes with %s%s%s"), *Name, *Ref.GetBoneName(Driver[I]).ToString(),
				Driver2[I] >= 0 ? TEXT(" and ") : TEXT(""), Driver2[I] >= 0 ? *Ref.GetBoneName(Driver2[I]).ToString() : TEXT(""));
	}
	// The order the bones are worked out in: each after its parent and after the bones it goes with - a helper after its
	// joint, wherever the two stand in the skeleton's list.
	Order.Reset(Num);
	{
		TArray<uint8> State;
		State.Init(0, Num);
		TFunction<void(int32)> Visit = [&](int32 I)
		{
			if (I < 0 || State[I] != 0)
				return;                                   // (done, or on the way: a loop is left as it stands)
			State[I] = 1;
			Visit(Ref.GetParentIndex(I));
			if (HelperDriver[I] != INDEX_NONE)
			{
				Visit(HelperDriver[I]);
				Visit(Ref.GetParentIndex(HelperDriver[I]));
			}
			if (LeaderIndex[I] == INDEX_NONE)
			{
				Visit(Driver[I]);
				Visit(Driver2[I]);
			}
			State[I] = 2;
			Order.Add(I);
		};
		for (int32 I = 0; I < Num; ++I)
			Visit(I);
	}
	SetComponentTickEnabled(true);
	Follow();
	SetVisibility(true);
}

void UMishiDress::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Follow();
}

void UMishiDress::Follow()
{
	const USkeletalMeshComponent* L = Leader.Get();
	const USkeletalMesh* Mesh = Cast<USkeletalMesh>(GetSkinnedAsset());
	const int32 Num = LeaderIndex.Num();
	if (!L || !Mesh || Num != BoneSpaceTransforms.Num() || Driver.Num() != Num || bFk.Num() != Num || bHelper.Num() != Num
		|| HelperDriver.Num() != Num || Order.Num() != Num)
		return;
	const TArray<FTransform>& Hers = L->GetComponentSpaceTransforms();
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	Component.SetNumUninitialized(Num);
	for (const int32 I : Order)
	{
		const int32 P = Ref.GetParentIndex(I);
		const bool bHersBone = Hers.IsValidIndex(LeaderIndex[I]);
		const bool bDriven = HelperDriver[I] != INDEX_NONE && HelperMode > 0 && (!bHelperOverHers[I] || HelperMode > 1);
		if (bDriven)
		{
			// moved with its joint as this body's own clips move it: the samples nearest the joint's turn now (its turn on its
			// parent, in this body's bone axes - hers are traded to them), weighted by the inverse square of how far
			const int32 D = HelperDriver[I];
			const FTransform DriverNow = Component[D].GetRelativeTransform(Component[Ref.GetParentIndex(D)]);
			const FQuat Now = DriverNow.GetRotation().GetNormalized();
			const TArray<float>& S = HelperSamples[HelperSamplesIndex[I]];
			const int32 Count = S.Num() / 11;
			int32 Best[3] = {INDEX_NONE, INDEX_NONE, INDEX_NONE};
			double Far[3] = {1e9, 1e9, 1e9};
			for (int32 K = 0; K < Count; ++K)
			{
				const float* F = &S[K * 11];
				const double Dot = FMath::Abs(Now.X * F[0] + Now.Y * F[1] + Now.Z * F[2] + Now.W * F[3]);
				const double Angle = 2.0 * FMath::Acos(FMath::Min(Dot, 1.0));
				for (int32 J = 0; J < 3; ++J)
					if (Angle < Far[J])
					{
						for (int32 M = 2; M > J; --M)
						{
							Far[M] = Far[M - 1];
							Best[M] = Best[M - 1];
						}
						Far[J] = Angle;
						Best[J] = K;
						break;
					}
			}
			FVector Place = FVector::ZeroVector;
			FVector4 Turn(0, 0, 0, 0);
			double Sum = 0.0;
			FQuat First = FQuat::Identity;
			for (int32 J = 0; J < 3; ++J)
			{
				if (Best[J] == INDEX_NONE)
					continue;
				const float* F = &S[Best[J] * 11];
				const double W = 1.0 / FMath::Square(Far[J] + 0.01);
				FQuat Q(F[7], F[8], F[9], F[10]);
				if (J == 0)
					First = Q;
				else if ((Q | First) < 0.0)
					Q = -Q;
				Place += W * FVector(F[4], F[5], F[6]);
				Turn += W * FVector4(Q.X, Q.Y, Q.Z, Q.W);
				Sum += W;
			}
			Place /= FMath::Max(Sum, 1e-9);
			FQuat Blend = FQuat(Turn.X, Turn.Y, Turn.Z, Turn.W).GetNormalized();
			if (HelperRatio[I] != 0.f && Best[0] != INDEX_NONE)
			{
				// past the samples (a06 bends her elbow to 135 degrees, the nude body's clips to 85) it goes on: the joint's turn
				// from the nearest sample on, the part of it the helper takes in the clips, round the joint
				const float* F0 = &S[Best[0] * 11];
				FQuat Further = (Now * FQuat(F0[0], F0[1], F0[2], F0[3]).Inverse()).GetNormalized();
				if (Further.W < 0.0)
					Further = -Further;
				FVector Axis;
				double Angle;
				Further.ToAxisAndAngle(Axis, Angle);
				const FQuat Part(Axis, Angle * HelperRatio[I]);
				const FVector Pivot = DriverNow.GetTranslation();
				Place = Pivot + Part.RotateVector(Place - Pivot);
				Blend = (Part * Blend).GetNormalized();
			}
			Component[I] = FTransform(Blend, Place, Ref.GetRefBonePose()[I].GetScale3D()) * Component[P];
		}
		else if (bHersBone && bHelper[I])
		{
			// a helper: how hers has moved on her parent since her bind pose (a turn and a shift in her parent's frame), put on
			// this body's own place on its parent - through the parents' traded axes
			const FTransform Now = Hers[LeaderIndex[I]].GetRelativeTransform(Hers[LeaderIndex[P]]);
			const FQuat B = BindTurn[P];
			const FQuat Turn = B.Inverse() * (Now.GetRotation() * HerOnParent[I].GetRotation().Inverse()) * B;
			const FVector Shift = B.Inverse().RotateVector(Now.GetTranslation() - HerOnParent[I].GetTranslation());
			const FTransform& Own = Ref.GetRefBonePose()[I];
			const FTransform OnParent((Turn * Own.GetRotation()).GetNormalized(), Own.GetTranslation() + Shift, Own.GetScale3D());
			Component[I] = OnParent * Component[P];
		}
		else if (bHersBone)
		{
			// her bones as hers are.  (Not "her turn away from her bind pose, on this body's bind pose": the two are bound in
			// other poses - the nude body's arms 17 degrees from a06's - while the joints still come where hers are, so the limb
			// turned off the line of its own bones: a crease in the bent elbow, 12-06 "右胳膊肘弯曲的地方，有一点点不对".)
			// With this body's own bone axes, where they are traded about: BindTurn
			Component[I] = Hers[LeaderIndex[I]];
			Component[I].SetRotation((Component[I].GetRotation() * BindTurn[I]).GetNormalized());
			if (bFk[I])          // (its parent is hers and came before it)
				Component[I].SetTranslation(Component[P].TransformPosition(Ref.GetRefBonePose()[I].GetTranslation()));
		}
		else
		{
			// the others, each with the bone it goes with
			Component[I] = Driver[I] >= 0 ? FromDriver[I] * Component[Driver[I]] : FromDriver[I];
			if (Driver2[I] >= 0)
			{
				const FTransform Other = FromDriver2[I] * Component[Driver2[I]];
				Component[I].SetRotation(FQuat::Slerp(Component[I].GetRotation(), Other.GetRotation(), 0.5f).GetNormalized());
				Component[I].SetTranslation(FMath::Lerp(Component[I].GetTranslation(), Other.GetTranslation(), 0.5));
			}
		}
	}
	for (int32 I = 0; I < Num; ++I)
	{
		const int32 Parent = Ref.GetParentIndex(I);
		BoneSpaceTransforms[I] = Parent >= 0 ? Component[I].GetRelativeTransform(Component[Parent]) : Component[I];
	}
	MarkRefreshTransformDirty();
}
