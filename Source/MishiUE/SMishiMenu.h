// The menu's pages (Slate, no UMG asset): the characters as cards; a character's page with her suits as cards (user 12-13:
// "按服装分组" - each suit's battle showcase and eros room on its card, "zhan dou" / "mi shi"), the picture of what is under the
// cursor large beside them.  The whole is laid out for 1920 x 1080 and scaled to the window.
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class AMishiMenuController;
class AMishiMenuInfo;
class SBox;
struct FSlateBrush;

class SMishiMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SMishiMenu) {}
		SLATE_ARGUMENT(AMishiMenuController*, Owner)
		SLATE_ARGUMENT(AMishiMenuInfo*, Info)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	/** A character's page; INDEX_NONE: the list of characters. */
	void ShowCharacter(int32 Index);
	/** Esc: from a character's page back to the list (true); on the list there is nothing to go back to (false). */
	bool Back();
	int32 NumCharacters() const { return Chars.Num(); }
	/** The map of a character's first battle (bRoom false) or first room; empty when she has none. */
	FString FirstMap(int32 Character, bool bRoom) const;

private:
	struct FEntry
	{
		FString Label;
		FString Map;
		int32 Image = INDEX_NONE;
	};
	/** One suit on a character's page (user 12-13: "by suit"): its battle showcase and / or its eros room (Map empty: none). */
	struct FSuit
	{
		FString Name;
		FString Sub;                     // the room's "zi shi N · room"
		int32 Image = INDEX_NONE;        // upright (3:4)
		FEntry Battle;
		FEntry Room;
	};
	struct FChar
	{
		FString Name;
		int32 Image = INDEX_NONE;
		int32 Outfits = 0;               // how many outfits she can be put in (menu.json "outfits")
		TArray<FEntry> Battles;
		TArray<FEntry> Rooms;
		TArray<FSuit> Suits;             // menu.json "suits"; made from the two lists above when an older list has none
	};

	TWeakObjectPtr<AMishiMenuController> Owner;
	TArray<FChar> Chars;
	TArray<TSharedPtr<FSlateBrush>> Brushes;        // one per picture of the info actor (which keeps the textures loaded)
	TSharedPtr<SBox> Page;
	FString Title;
	int32 Current = INDEX_NONE;                     // whose page is shown
	int32 HoveredCard = INDEX_NONE;                 // the card under the cursor on the list
	int32 HoveredSuit = INDEX_NONE;                 // the suit card under the cursor on a page
	FString HoveredMap;                             // the entry under the cursor on a page
	int32 BigImage = INDEX_NONE;                    // what the page's large picture shows

	const FSlateBrush* Brush(int32 Image) const;
	TSharedRef<SWidget> ListPage();
	TSharedRef<SWidget> CharacterPage(int32 Index);
	TSharedRef<SWidget> SuitCard(const FSuit& S, int32 SuitIndex);
	TSharedRef<SWidget> TextButton(const FText& Label, TFunction<void()> OnClick, float Width);
};
