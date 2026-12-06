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
	const int32 N = Chars.Num();
	const float W = N <= 4 ? 360.f : N <= 5 ? 300.f : 260.f, H = W * 4.f / 3.f;
	const int32 Cols = FMath::Clamp(int32(1800.f / (W + 36.f)), 1, FMath::Max(N, 1));
	TSharedRef<SVerticalBox> Rows = SNew(SVerticalBox);
	TSharedPtr<SHorizontalBox> Row;
	for (int32 I = 0; I < N; ++I)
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
					SNew(STextBlock).Font(Font(28, true)).ColorAndOpacity(Ink).Text(FText::FromString(C.Name))
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(FMargin(0.f, 4.f, 0.f, 8.f))
				[
					SNew(STextBlock).Font(Font(15)).ColorAndOpacity(Dim).Text(Count)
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

TSharedRef<SWidget> SMishiMenu::Entry(const FEntry& E, bool bRoom)
{
	const FVector2D Size = bRoom ? FVector2D(288.f, 162.f) : FVector2D(162.f, 216.f);
	const FString Map = E.Map;
	const int32 Image = E.Image;
	return SNew(SButton)
		.IsFocusable(false)
		.ContentPadding(FMargin(6.f))
		.ButtonColorAndOpacity_Lambda([this, Map]() { return FSlateColor(HoveredMap == Map ? CardHover : Card); })
		.OnHovered_Lambda([this, Map, Image]() { HoveredMap = Map; BigImage = Image != INDEX_NONE ? Image : BigImage; })
		.OnUnhovered_Lambda([this, Map]() { if (HoveredMap == Map) HoveredMap.Empty(); })
		.OnClicked_Lambda([this, Map]() { if (Owner.IsValid()) Owner->Go(Map, Current); return FReply::Handled(); })
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SBox).WidthOverride(Size.X).HeightOverride(Size.Y)
				[
					SNew(SImage).Image(Brush(E.Image))
				]
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(FMargin(0.f, 8.f, 0.f, 4.f))
			[
				SNew(STextBlock).Font(Font(16)).ColorAndOpacity(Ink).Text(FText::FromString(E.Label))
			]
		];
}

TSharedRef<SWidget> SMishiMenu::CharacterPage(int32 Index)
{
	const FChar& C = Chars[Index];
	TSharedRef<SVerticalBox> Right = SNew(SVerticalBox);
	Right->AddSlot().AutoHeight().Padding(FMargin(0.f, 0.f, 0.f, 22.f))
	[
		SNew(STextBlock).Font(Font(44, true)).ColorAndOpacity(Ink).Text(FText::FromString(C.Name))
	];
	auto Section = [this, Right](const FText& Head, const TArray<FEntry>& List, bool bRoom, const FText& None)
	{
		Right->AddSlot().AutoHeight().Padding(FMargin(0.f, 18.f, 0.f, 10.f))
		[
			SNew(STextBlock).Font(Font(22, true)).ColorAndOpacity(Accent).Text(Head)
		];
		if (List.Num() == 0)
		{
			Right->AddSlot().AutoHeight().Padding(FMargin(2.f, 0.f, 0.f, 6.f))
			[
				SNew(STextBlock).Font(Font(16)).ColorAndOpacity(Dim).Text(None)
			];
			return;
		}
		TSharedRef<SWrapBox> Wrap = SNew(SWrapBox).PreferredSize(1040.f);
		for (const FEntry& E : List)
			Wrap->AddSlot().Padding(FMargin(0.f, 0.f, 14.f, 14.f))[Entry(E, bRoom)];
		Right->AddSlot().AutoHeight()[Wrap];
	};
	// "zhan dou zhan shi" / "mi shi" / "ta hai mei you mi shi chang jing"
	Section(MISHI_TEXT("\u6218\u6597\u5C55\u793A"), C.Battles, false, MISHI_TEXT("\u5979\u8FD8\u6CA1\u6709\u6218\u6597\u5C55\u793A"));
	Section(MISHI_TEXT("\u5BC6\u5BA4"), C.Rooms, true, MISHI_TEXT("\u5979\u8FD8\u6CA1\u6709\u5BC6\u5BA4\u573A\u666F"));
	Right->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(FMargin(0.f, 34.f, 0.f, 0.f))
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
