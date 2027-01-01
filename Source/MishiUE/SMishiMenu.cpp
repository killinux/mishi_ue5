#include "SMishiMenu.h"
#include "MishiMenu.h"
#include "Dom/JsonObject.h"
#include "Engine/Texture2D.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateBrush.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

// The labels are written as \u escapes so the sources stay ASCII whatever code page the compiler reads them in.
#define MISHI_TEXT(S) FText::FromString(FString(TEXT(S)))

namespace
{
	FSlateFontInfo Font(int32 Size, bool bBold = false) { return FCoreStyle::GetDefaultFontStyle(bBold ? "Bold" : "Regular", Size); }
	const FLinearColor Ink(0.96f, 0.94f, 0.92f, 1.f);
	const FLinearColor Dim(0.66f, 0.64f, 0.63f, 1.f);
	const FLinearColor Accent(0.95f, 0.50f, 0.32f, 1.f);       // the panel's "on" colour
	const FLinearColor Card(0.11f, 0.11f, 0.13f, 0.94f);
	const FLinearColor CardHover(0.36f, 0.18f, 0.12f, 0.97f);
	const FLinearColor Inner(0.22f, 0.22f, 0.25f, 1.f);          // a button on a card
	const FLinearColor Ground(0.03f, 0.03f, 0.04f, 1.f);
	const FVector2D Design(1920.f, 1080.f);
}

const FSlateBrush* SMishiMenu::Brush(int32 Image) const
{
	return Brushes.IsValidIndex(Image) && Brushes[Image].IsValid() ? Brushes[Image].Get() : FCoreStyle::Get().GetBrush("WhiteBrush");
}

FString SMishiMenu::FirstMap(int32 Character, bool bRoom) const
{
	if (!Chars.IsValidIndex(Character))
		return FString();
	const TArray<FEntry>& List = bRoom ? Chars[Character].Rooms : Chars[Character].Battles;
	return List.Num() ? List[0].Map : FString();
}

void SMishiMenu::Construct(const FArguments& InArgs)
{
	Owner = InArgs._Owner;
	if (const AMishiMenuInfo* Info = InArgs._Info)
	{
		for (UTexture2D* T : Info->Images)
		{
			TSharedPtr<FSlateBrush> B = MakeShared<FSlateBrush>();
			B->DrawAs = ESlateBrushDrawType::Image;
			if (T)
			{
				B->SetResourceObject(T);
				B->ImageSize = FVector2D(T->GetSizeX(), T->GetSizeY());
			}
			Brushes.Add(B);
		}
		TSharedPtr<FJsonObject> Root;
		if (FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Info->MenuJson), Root) && Root.IsValid())
		{
			Root->TryGetStringField(TEXT("title"), Title);
			const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
			if (Root->TryGetArrayField(TEXT("characters"), List))
				for (const TSharedPtr<FJsonValue>& V : *List)
				{
					const TSharedPtr<FJsonObject> O = V->AsObject();
					if (!O.IsValid())
						continue;
					FChar& C = Chars.AddDefaulted_GetRef();
					O->TryGetStringField(TEXT("name"), C.Name);
					double D = -1.0;
					if (O->TryGetNumberField(TEXT("image"), D))
						C.Image = int32(D);
					if (O->TryGetNumberField(TEXT("outfits"), D))
						C.Outfits = int32(D);
					auto Read = [](const TSharedPtr<FJsonObject>& Obj, const TCHAR* Key, TArray<FEntry>& Out)
					{
						const TArray<TSharedPtr<FJsonValue>>* Items = nullptr;
						if (!Obj->TryGetArrayField(Key, Items))
							return;
						for (const TSharedPtr<FJsonValue>& It : *Items)
						{
							const TSharedPtr<FJsonObject> E = It->AsObject();
							if (!E.IsValid())
								continue;
							FEntry& Entry = Out.AddDefaulted_GetRef();
							E->TryGetStringField(TEXT("label"), Entry.Label);
							E->TryGetStringField(TEXT("map"), Entry.Map);
							double Img = -1.0;
							if (E->TryGetNumberField(TEXT("image"), Img))
								Entry.Image = int32(Img);
						}
					};
					Read(O, TEXT("battles"), C.Battles);
					Read(O, TEXT("rooms"), C.Rooms);
					auto ReadOne = [](const TSharedPtr<FJsonObject>& Obj, const TCHAR* Key, FEntry& Out)
					{
						const TSharedPtr<FJsonObject>* E = nullptr;
						if (!Obj->TryGetObjectField(Key, E) || !E || !E->IsValid())
							return;
						(*E)->TryGetStringField(TEXT("label"), Out.Label);
						(*E)->TryGetStringField(TEXT("map"), Out.Map);
						double Img = -1.0;
						if ((*E)->TryGetNumberField(TEXT("image"), Img))
							Out.Image = int32(Img);
					};
					const TArray<TSharedPtr<FJsonValue>>* SuitList = nullptr;
					if (O->TryGetArrayField(TEXT("suits"), SuitList))
						for (const TSharedPtr<FJsonValue>& SV : *SuitList)
						{
							const TSharedPtr<FJsonObject> SO = SV->AsObject();
							if (!SO.IsValid())
								continue;
							FSuit& S = C.Suits.AddDefaulted_GetRef();
							SO->TryGetStringField(TEXT("name"), S.Name);
							SO->TryGetStringField(TEXT("sub"), S.Sub);
							double Img = -1.0;
							if (SO->TryGetNumberField(TEXT("image"), Img))
								S.Image = int32(Img);
							ReadOne(SO, TEXT("battle"), S.Battle);
							ReadOne(SO, TEXT("room"), S.Room);
						}
					// (a list made before the suits: every battle and every room a card of its own)
					if (C.Suits.Num() == 0)
					{
						for (const FEntry& B : C.Battles)
						{
							FSuit& S = C.Suits.AddDefaulted_GetRef();
							S.Name = B.Label;
							S.Image = B.Image;
							S.Battle = B;
						}
						for (const FEntry& R : C.Rooms)
						{
							FSuit& S = C.Suits.AddDefaulted_GetRef();
							S.Name = R.Label;
							S.Image = R.Image;
							S.Room = R;
						}
					}
				}
		}
	}
	if (Title.IsEmpty())
		Title = TEXT("Mishi");

	ChildSlot
	[
		SNew(SOverlay)
		// the ground, and on a character's page her picture filling the window behind, dimmed
		+ SOverlay::Slot()
		[
			SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush")).BorderBackgroundColor(Ground)
		]
		+ SOverlay::Slot()
		[
			SNew(SScaleBox)
			.Stretch(EStretch::ScaleToFill)
			.Visibility_Lambda([this]() { return Current != INDEX_NONE ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			[
				SNew(SImage)
				.Image_Lambda([this]() { return Brush(BigImage); })
				.ColorAndOpacity(FLinearColor(0.16f, 0.15f, 0.16f, 1.f))
			]
		]
		+ SOverlay::Slot()
		[
			SNew(SScaleBox)
			.Stretch(EStretch::ScaleToFit)
			[
				SNew(SBox)
				.WidthOverride(Design.X)
				.HeightOverride(Design.Y)
				[
					SNew(SOverlay)
					+ SOverlay::Slot()
					[
						SAssignNew(Page, SBox)
					]
					// the title, and what the page is
					+ SOverlay::Slot()
					.HAlign(HAlign_Left)
					.VAlign(VAlign_Top)
					.Padding(FMargin(56.f, 36.f))
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(STextBlock).Font(Font(34, true)).ColorAndOpacity(Ink).Text_Lambda([this]() { return FText::FromString(Title); })
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(FMargin(2.f, 4.f, 0.f, 0.f))
						[
							// "xuan ze jue se" on the list
							SNew(STextBlock).Font(Font(16)).ColorAndOpacity(Dim)
							.Text_Lambda([this]() { return Current == INDEX_NONE ? MISHI_TEXT("\u9009\u62E9\u89D2\u8272") : FText::GetEmpty(); })
						]
					]
					// "tui chu" - quit
					+ SOverlay::Slot()
					.HAlign(HAlign_Right)
					.VAlign(VAlign_Top)
					.Padding(FMargin(56.f, 40.f))
					[
						TextButton(MISHI_TEXT("\u9000\u51FA"), [this]() { if (Owner.IsValid()) Owner->Quit(); }, 110.f)
					]
				]
			]
		]
	];
	ShowCharacter(INDEX_NONE);
}

TSharedRef<SWidget> SMishiMenu::TextButton(const FText& Label, TFunction<void()> OnClick, float Width)
{
	return SNew(SBox)
		.MinDesiredWidth(Width)
		.HeightOverride(48.f)
		[
			SNew(SButton)
			.IsFocusable(false)
			.HAlign(HAlign_Center)
			.VAlign(VAlign_Center)
			.ButtonColorAndOpacity(FSlateColor(Card))
			.OnClicked_Lambda([OnClick]() { if (OnClick) OnClick(); return FReply::Handled(); })
			[
				SNew(STextBlock).Font(Font(17)).ColorAndOpacity(Ink).Text(Label)
			]
		];
}

void SMishiMenu::ShowCharacter(int32 Index)
{
	Current = Chars.IsValidIndex(Index) ? Index : INDEX_NONE;
	HoveredCard = INDEX_NONE;
	HoveredSuit = INDEX_NONE;
	HoveredMap.Empty();
	BigImage = Current != INDEX_NONE ? Chars[Current].Image : INDEX_NONE;
	if (Page.IsValid())
		Page->SetContent(Current == INDEX_NONE ? ListPage() : CharacterPage(Current));
}

bool SMishiMenu::Back()
{
	if (Current == INDEX_NONE)
		return false;
	ShowCharacter(INDEX_NONE);
	return true;
}

TSharedRef<SWidget> SMishiMenu::ListPage()
{
	// The cards in rows, each row centred (user 12-06: "人物现在比较多了，菜单也看下，怎么排列一下" - five cards of 360 in one row
	// ran off both sides of the 1920 page): smaller as there are more of them, a new row past what one holds, the rows scrolled
	// when they do not fit.
	// A card is its picture plus a frame: the slot's 18 and the button's ContentPadding 10 on each side and the button style's
	// own padding - 81 px measured (12-19: six cards of 260 came to 2046 px and the sixth was cut off at 1920).
	// Below the picture its name and counts take 118 px more (measured); the rows get 760 px of the page (between the title
	// and the hint at the bottom, each row's own 28 below it - 12-19: seven cards in one row of 200 ran into the hint, and two
	// rows counted with 840 still touched it).  So the number of rows is the one that gives the biggest cards that fit both ways.
	const int32 N = FMath::Max(Chars.Num(), 1);
	const float Frame = 84.f, Text = 118.f, PageH = 760.f, RowGap = 28.f;
	float W = 0.f;
	int32 Cols = N;
	for (int32 R = 1; R <= N; ++R)
	{
		const int32 C = FMath::DivideAndRoundUp(N, R);
		const float ByWidth = 1800.f / float(C) - Frame;
		const float ByHeight = ((PageH - RowGap * float(R - 1)) / float(R) - Text) * 3.f / 4.f;
		const float Fit = FMath::Min3(360.f, ByWidth, ByHeight);
		if (Fit > W + 0.5f)
		{
			W = Fit;
			Cols = C;
		}
	}
	W = FMath::Max(W, 120.f);
	Cols = FMath::Min(Cols, FMath::FloorToInt(1800.f / (120.f + Frame)));
	const float H = W * 4.f / 3.f;
	// With 15 characters a picture is 141 px wide. Long names and three counts must not widen their row.
	auto Caption = [W](const FText& Label, const FSlateFontInfo& Typeface, FLinearColor Color)
	{
		return SNew(SBox).WidthOverride(W)
		[
			SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
			.HAlign(HAlign_Center)
			[
				SNew(STextBlock).Font(Typeface).ColorAndOpacity(Color).Text(Label)
			]
		];
	};
	TSharedRef<SVerticalBox> Rows = SNew(SVerticalBox);
	TSharedPtr<SHorizontalBox> Row;
	for (int32 I = 0; I < Chars.Num(); ++I)
	{
		if (I % Cols == 0)
		{
			Row = SNew(SHorizontalBox);
			Rows->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(FMargin(0.f, 0.f, 0.f, 28.f))[Row.ToSharedRef()];
		}
		const FChar& C = Chars[I];
		// "zhan dou N \u00B7 mi shi N" (\u00B7 "fu zhuang N")
		FText Count = FText::Format(MISHI_TEXT("\u6218\u6597 {0} \u00B7 \u5BC6\u5BA4 {1}"), FText::AsNumber(C.Battles.Num()), FText::AsNumber(C.Rooms.Num()));
		if (C.Outfits > 1)
			Count = FText::Format(MISHI_TEXT("{0} \u00B7 \u670D\u88C5 {1}"), Count, FText::AsNumber(C.Outfits));
		Row->AddSlot()
		.AutoWidth()
		.Padding(FMargin(18.f, 0.f))
		[
			SNew(SButton)
			.IsFocusable(false)
			.ContentPadding(FMargin(10.f))
			.ButtonColorAndOpacity_Lambda([this, I]() { return FSlateColor(HoveredCard == I ? CardHover : Card); })
			.OnHovered_Lambda([this, I]() { HoveredCard = I; })
			.OnUnhovered_Lambda([this, I]() { if (HoveredCard == I) HoveredCard = INDEX_NONE; })
			.OnClicked_Lambda([this, I]() { ShowCharacter(I); return FReply::Handled(); })
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SBox).WidthOverride(W).HeightOverride(H)
					[
						SNew(SImage).Image(Brush(C.Image))
					]
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(FMargin(0.f, 14.f, 0.f, 0.f))
				[
					Caption(FText::FromString(C.Name), Font(28, true), Ink)
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(FMargin(0.f, 4.f, 0.f, 8.f))
				[
					Caption(Count, Font(15), Dim)
				]
			]
		];
	}
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.FillHeight(1.f)
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		.Padding(FMargin(0.f, 150.f, 0.f, 0.f))
		[
			SNew(SScrollBox)
			+ SScrollBox::Slot()
			[
				Rows
			]
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.HAlign(HAlign_Center)
		.Padding(FMargin(0.f, 0.f, 0.f, 48.f))
		[
			// "dian xuan yi wei jue se; zai chang jing li an Esc hui dao zhe li"
			SNew(STextBlock).Font(Font(15)).ColorAndOpacity(Dim).Text(MISHI_TEXT("\u70B9\u9009\u4E00\u4F4D\u89D2\u8272\uFF1B\u5728\u573A\u666F\u91CC\u6309 Esc \u56DE\u5230\u8FD9\u91CC"))
		];
}

TSharedRef<SWidget> SMishiMenu::SuitCard(const FSuit& S, int32 SuitIndex)
{
	// one suit: its picture (upright), its name, the room's "zi shi N \u00B7 room" under it, and a button for each scene it has -
	// "zhan dou" (its battle showcase) / "mi shi" (its eros room).  A click on the card itself opens the first of them.
	const float W = 150.f, H = 200.f;
	const int32 Image = S.Image;
	const FString First = !S.Battle.Map.IsEmpty() ? S.Battle.Map : S.Room.Map;
	TSharedRef<SHorizontalBox> Buttons = SNew(SHorizontalBox);
	auto Add = [this, &Buttons, SuitIndex, Image](const FEntry& E, const FText& Label)
	{
		if (E.Map.IsEmpty())
			return;
		const FString Map = E.Map;
		Buttons->AddSlot()
		.FillWidth(1.f)
		.Padding(FMargin(2.f, 0.f))
		[
			SNew(SBox).HeightOverride(34.f)
			[
				SNew(SButton)
				.IsFocusable(false)
				.HAlign(HAlign_Center)
				.VAlign(VAlign_Center)
				.ButtonColorAndOpacity_Lambda([this, Map]() { return FSlateColor(HoveredMap == Map ? Accent : Inner); })
				.OnHovered_Lambda([this, Map, SuitIndex, Image]() { HoveredMap = Map; HoveredSuit = SuitIndex; if (Image != INDEX_NONE) BigImage = Image; })
				.OnUnhovered_Lambda([this, Map]() { if (HoveredMap == Map) HoveredMap.Empty(); })
				.OnClicked_Lambda([this, Map]() { if (Owner.IsValid()) Owner->Go(Map, Current); return FReply::Handled(); })
				[
					SNew(STextBlock).Font(Font(15)).ColorAndOpacity(Ink).Text(Label)
				]
			]
		];
	};
	Add(S.Battle, MISHI_TEXT("\u6218\u6597"));          // "zhan dou"
	Add(S.Room, MISHI_TEXT("\u5BC6\u5BA4"));            // "mi shi"
	return SNew(SButton)
		.IsFocusable(false)
		.ContentPadding(FMargin(6.f))
		.ButtonColorAndOpacity_Lambda([this, SuitIndex]() { return FSlateColor(HoveredSuit == SuitIndex ? CardHover : Card); })
		.OnHovered_Lambda([this, SuitIndex, Image]() { HoveredSuit = SuitIndex; if (Image != INDEX_NONE) BigImage = Image; })
		.OnUnhovered_Lambda([this, SuitIndex]() { if (HoveredSuit == SuitIndex) HoveredSuit = INDEX_NONE; })
		.OnClicked_Lambda([this, First]() { if (Owner.IsValid() && !First.IsEmpty()) Owner->Go(First, Current); return FReply::Handled(); })
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SBox).WidthOverride(W).HeightOverride(H)
				[
					SNew(SImage).Image(Brush(S.Image))
				]
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(FMargin(0.f, 8.f, 0.f, 0.f))
			[
				SNew(STextBlock).Font(Font(17, true)).ColorAndOpacity(Ink).Text(FText::FromString(S.Name))
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(FMargin(0.f, 2.f, 0.f, 6.f))
			[
				SNew(STextBlock).Font(Font(12)).ColorAndOpacity(Dim).Text(FText::FromString(S.Sub.IsEmpty() ? FString(TEXT(" ")) : S.Sub))
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SBox).WidthOverride(W)
				[
					Buttons
				]
			]
		];
}

TSharedRef<SWidget> SMishiMenu::CharacterPage(int32 Index)
{
	const FChar& C = Chars[Index];
	TSharedRef<SVerticalBox> Right = SNew(SVerticalBox);
	Right->AddSlot().AutoHeight().Padding(FMargin(0.f, 0.f, 0.f, 4.f))
	[
		SNew(STextBlock).Font(Font(44, true)).ColorAndOpacity(Ink).Text(FText::FromString(C.Name))
	];
	// "N tao fu zhuang \u00B7 zhan dou N \u00B7 mi shi N"
	Right->AddSlot().AutoHeight().Padding(FMargin(2.f, 0.f, 0.f, 18.f))
	[
		SNew(STextBlock).Font(Font(16)).ColorAndOpacity(Dim)
		.Text(FText::Format(MISHI_TEXT("{0} \u5957\u670D\u88C5 \u00B7 \u6218\u6597 {1} \u00B7 \u5BC6\u5BA4 {2}"),
			FText::AsNumber(C.Suits.Num()), FText::AsNumber(C.Battles.Num()), FText::AsNumber(C.Rooms.Num())))
	];
	if (C.Suits.Num() == 0)
	{
		// "ta hai mei you chang jing"
		Right->AddSlot().AutoHeight()[SNew(STextBlock).Font(Font(16)).ColorAndOpacity(Dim).Text(MISHI_TEXT("\u5979\u8FD8\u6CA1\u6709\u573A\u666F"))];
	}
	else
	{
		// the suits as cards, six a row, scrolled when they do not fit the page
		TSharedRef<SWrapBox> Wrap = SNew(SWrapBox).PreferredSize(1070.f);
		for (int32 I = 0; I < C.Suits.Num(); ++I)
			Wrap->AddSlot().Padding(FMargin(0.f, 0.f, 14.f, 14.f))[SuitCard(C.Suits[I], I)];
		Right->AddSlot().AutoHeight()
		[
			SNew(SBox).MaxDesiredHeight(700.f)
			[
				SNew(SScrollBox)
				+ SScrollBox::Slot()
				[
					Wrap
				]
			]
		];
	}
	Right->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(FMargin(0.f, 24.f, 0.f, 0.f))
	[
		// "fan hui" - back to the list
		TextButton(MISHI_TEXT("\u8FD4\u56DE"), [this]() { Back(); }, 140.f)
	];

	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		.Padding(FMargin(90.f, 120.f, 50.f, 60.f))
		[
			SNew(SBox).WidthOverride(600.f).HeightOverride(800.f)
			[
				SNew(SScaleBox)
				.Stretch(EStretch::ScaleToFill)
				[
					SNew(SImage).Image_Lambda([this]() { return Brush(BigImage); })
				]
			]
		]
		+ SHorizontalBox::Slot()
		.FillWidth(1.f)
		.VAlign(VAlign_Center)
		.Padding(FMargin(30.f, 120.f, 90.f, 60.f))
		[
			Right
		];
}

#undef MISHI_TEXT
