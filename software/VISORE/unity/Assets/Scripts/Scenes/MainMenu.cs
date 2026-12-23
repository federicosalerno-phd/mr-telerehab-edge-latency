// MAINMENU.CS - The first scene of the app: choose ACTIVE, PASSIVE or EXIT
// =====================================================================
// The panel is the same MRTK panel of the other scenes, laid out by the Editor builder
// (AppScenesBuilder.cs): title "Choose a mode", one line that explains the two modes and
// three buttons. Their OnClick calls OpenActive, OpenPassive and ExitApp (wired in the
// scene, visible in the Inspector). At start the panel goes in front of the eyes and then
// follows the gaze calmly, like the passive panel (PannelloCheSegue, same distance,
// height and tolerances).

using Com.TreDLab.VisorePassivo;
using Microsoft.MixedReality.Toolkit.UI;
using UnityEngine;

namespace Com.TreDLab.Scenes
{
    /// <summary>The mode menu: Active, Passive, Exit.</summary>
    [DisallowMultipleComponent]
    public sealed class MainMenu : MonoBehaviour
    {
        private const string Prefix = "[MainMenu] ";

        [Tooltip("The panel root (ModeMenu)")]
        [SerializeField] private Transform panel;
        [SerializeField] private ButtonConfigHelper activeButton;
        [SerializeField] private ButtonConfigHelper passiveButton;
        [SerializeField] private ButtonConfigHelper exitButton;
        [Tooltip("Yes = the panel goes in front of the eyes and follows the gaze calmly; No = it stays where it is "
                 + "in the scene")]
        [SerializeField] private bool followGaze = true;

        private PannelloCheSegue placement;
        private Transform head;

        /// <summary>Opens the active headset (the headset tracks the healthy hand).</summary>
        public void OpenActive() => AppScenes.Load(AppScenes.Active);

        /// <summary>Opens the passive headset (hand and feedback from the patient PC).</summary>
        public void OpenPassive() => AppScenes.Load(AppScenes.Passive);

        /// <summary>Closes the app.</summary>
        public void ExitApp() => AppScenes.Quit();

        private void Start()
        {
            // icons: the active mode reads the hand joints, the passive mode shows a hand that arrives from the PC
            ButtonLook.Apply(activeButton, null, "IconHandJoint");
            ButtonLook.Apply(passiveButton, null, "IconHandMesh");
            ButtonLook.Apply(exitButton, null, "IconClose");
            if (panel == null)
            {
                Debug.LogWarning(Prefix + "panel reference missing: the menu stays where it is in the scene");
                return;
            }
            ImpostazioniPannello settings = PanelLayout.GazeSettings();
            settings.Segue = followGaze;
            placement = new PannelloCheSegue(panel, PanelLayout.TitleBarCentre(panel), settings);
            if (followGaze)
            {
                PanelLayout.DisableManipulators(panel);
            }
            placement.Ricentra();
        }

        private void Update()
        {
            if (head == null && Camera.main != null)
            {
                head = Camera.main.transform;
            }
            placement?.Aggiorna(head, Time.unscaledDeltaTime);
        }
    }
}
