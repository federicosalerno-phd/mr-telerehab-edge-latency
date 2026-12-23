// BACKTOMENUBUTTON.CS - The "Menu" button of the Passive and Active scenes
// ======================================================================
// Sits on the panel's TitleBar/ButtonExit (the old exit button of the active app). The
// Editor builder (AppScenesBuilder.cs) removes the button's old commands (hide the panel,
// show the old START menu) and wires its OnClick to GoToMenu, so the link is visible in the
// Inspector. At start the button gets the "Menu" label and the home icon.
// In the Passive scene the passive panel keeps the button visible at the start of the title
// bar (VisorePassivo > Mostra Pulsante Menu); in the Active scene it stays where it was.

using Microsoft.MixedReality.Toolkit.UI;
using UnityEngine;

namespace Com.TreDLab.Scenes
{
    /// <summary>Goes back to the Menu scene.</summary>
    [DisallowMultipleComponent]
    public sealed class BackToMenuButton : MonoBehaviour
    {
        [Tooltip("Text under the icon")]
        [SerializeField] private string label = "Menu";
        [Tooltip("Icon of the MRTK icon set (DefaultIconSet)")]
        [SerializeField] private string iconName = "IconHome";

        /// <summary>Loads the Menu scene (called by the button's OnClick).</summary>
        public void GoToMenu() => AppScenes.Load(AppScenes.Menu);

        private void Awake()
        {
            ButtonLook.Apply(GetComponent<ButtonConfigHelper>(), label, iconName);
        }
    }

    /// <summary>Label and icon of an MRTK HoloLens 2 button.</summary>
    public static class ButtonLook
    {
        /// <summary>Shows the label under the icon (the panel buttons have it hidden) and sets the icon.</summary>
        /// <param name="button">The button's ButtonConfigHelper (nothing happens if null).</param>
        /// <param name="label">Text under the icon; empty = leave the label as it is.</param>
        /// <param name="iconName">Name in the button's icon set; empty = leave the icon as it is.</param>
        public static void Apply(ButtonConfigHelper button, string label, string iconName)
        {
            if (button == null)
            {
                return;
            }
            if (!string.IsNullOrEmpty(label))
            {
                Transform text = button.transform.Find("IconAndText/TextMeshPro");
                if (text != null && !text.gameObject.activeSelf)
                {
                    text.gameObject.SetActive(true);
                }
                button.MainLabelText = label;
            }
            if (!string.IsNullOrEmpty(iconName) && button.IconSet != null)
            {
                button.SetQuadIconByName(iconName);
            }
        }
    }
}
