// APPSCENES.CS - The three scenes of the headset app and how to move between them
// ==============================================================================
// Since 23/11 the app starts in the Menu scene, where the patient chooses the mode:
//   Menu    -> panel with ACTIVE, PASSIVE, EXIT (MainMenu.cs)
//   Passive -> the passive headset (VisorePassivo): hand and feedback from the patient PC
//   Active  -> the active headset (HandTracking): the headset tracks the healthy hand
// Passive and Active have a "Menu" button on their panel (BackToMenuButton.cs) that
// comes back here. Every scene is self-contained (its own MRTK, camera and panel) and
// is loaded in Single mode: the previous scene is destroyed, so its UDP ports close
// (VisorePassivo.OnDestroy, HandTracking.OnDestroy) and can be opened again later.
// The scenes are created from SampleScene by the Editor menu PLP > Scenes (AppScenesBuilder.cs)
// and must be in the build list in this order: Menu, Passive, Active.

using UnityEngine;
using UnityEngine.SceneManagement;

namespace Com.TreDLab.Scenes
{
    /// <summary>Names of the app scenes and the scene switch used by every button.</summary>
    public static class AppScenes
    {
        /// <summary>First scene of the build: the mode menu.</summary>
        public const string Menu = "Menu";

        /// <summary>Passive headset: hand and feedback come from the patient PC.</summary>
        public const string Passive = "Passive";

        /// <summary>Active headset: the headset tracks the healthy hand.</summary>
        public const string Active = "Active";

        private const string Prefix = "[Scenes] ";

        private static bool loading;       // a second press while a scene is loading is ignored

        /// <summary>Loads a scene in place of the current one (Single mode).</summary>
        /// <param name="sceneName">Menu, Passive or Active.</param>
        public static void Load(string sceneName)
        {
            if (loading)
            {
                Debug.Log(Prefix + $"scene {sceneName} ignored: another scene is already loading");
                return;
            }
            if (!Application.CanStreamedLevelBeLoaded(sceneName))
            {
                Debug.LogError(Prefix + $"scene {sceneName} is not in the build list (File > Build Settings): "
                               + "use the Editor menu PLP > Scenes");
                return;
            }
            loading = true;
            Debug.Log(Prefix + $"loading scene {sceneName}");
            SceneManager.LoadScene(sceneName, LoadSceneMode.Single);
        }

        /// <summary>Closes the app (in the Editor: stops Play).</summary>
        public static void Quit()
        {
            Debug.Log(Prefix + "exit requested");
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }

        // Static fields survive between Editor Play sessions when domain reload is off: reset them at every start
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetOnStart()
        {
            loading = false;
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneLoaded += OnSceneLoaded;
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode) => loading = false;
    }
}
