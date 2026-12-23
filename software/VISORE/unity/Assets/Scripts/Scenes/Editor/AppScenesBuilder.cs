// APPSCENESBUILDER.CS - Editor menu "PLP > Scenes": creates Menu, Passive and Active from SampleScene
// ==================================================================================================
// Until 22/11 the app had one scene (SampleScene) with both versions inside: the passive headset
// (VISORE PASSIVO) switched on and the old active app (HandTracking) switched off, or the other way
// round with the menu "PLP > Visore passivo > Torna alla versione attiva". Since 23/11 there are
// three scenes, all copies of SampleScene (same MRTK, camera, panel, realistic hand and skin):
//   - Passive: SampleScene as it is (passive on, active off) + the "Menu" button on the panel
//     (TitleBar/ButtonExit -> BackToMenuButton) + panel 0.10 m above the line of sight (was 0.19 m);
//   - Active:  passive off, HandTracking on, the realistic hand of the active version (MANO REALISTICA
//     ATTIVA) as before + the "Menu" button + an English title (ActiveModePanel);
//   - Menu:    only MRTK, camera and the panel, laid out as "Choose a mode" with ACTIVE, PASSIVE, EXIT
//     (MainMenu); the hands and the two apps are removed.
// The objects of the other version stay (switched off) in Passive and Active, so the menus
// "PLP > Visore passivo > 1/3" keep working in both scenes.
// Build list: Menu, Passive, Active (SampleScene stays on disk as the reference, out of the build).
// Lives in an "Editor" folder: not part of the headset app.

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Com.TreDLab.HandExercise;
using Microsoft.MixedReality.Toolkit.UI;
using TMPro;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;
using PassiveHeadset = Com.TreDLab.VisorePassivo.VisorePassivo;

namespace Com.TreDLab.Scenes.Tools
{
    /// <summary>Creates the three app scenes from SampleScene and sets the build list.</summary>
    public static class AppScenesBuilder
    {
        /// <summary>The single scene used until 22/11: the source of the copies.</summary>
        public const string SourcePath = Folder + "SampleScene.unity";

        /// <summary>First scene of the build.</summary>
        public const string MenuPath = Folder + AppScenes.Menu + ".unity";

        /// <summary>Passive headset.</summary>
        public const string PassivePath = Folder + AppScenes.Passive + ".unity";

        /// <summary>Active headset.</summary>
        public const string ActivePath = Folder + AppScenes.Active + ".unity";

        private const string Folder = "Assets/Scenes/";
        private const string Prefix = "[Scenes] ";
        private const string PanelPath = "Menus/ExercisesMenu";

        // passive panel measures (PannelloVisore.cs), reused for the Menu panel so the two look alike
        private const float BelowBar = 0.004f;
        private const float SubtitleHeight = 0.030f;
        private const float BelowSubtitle = 0.010f;
        private const float ButtonRadius = 0.024f;
        private const float ButtonStep = 0.10f;
        private const float SubtitleSize = 0.6f;
        private const float TitleMinimum = 0.6f;
        private static readonly Color SubtitleColour = new Color(0.80f, 0.84f, 0.90f);

        private const string MenuTitle = "Choose a mode";
        private const string MenuSubtitle = "ACTIVE: the headset follows your healthy hand.\n"
                                            + "PASSIVE: the hand and the feedback come from the patient PC.";

        [MenuItem("PLP/Scenes/1 - Create Menu, Passive and Active from SampleScene", priority = 1)]
        private static void CreateFromMenu()
        {
            bool exist = File.Exists(MenuPath) || File.Exists(PassivePath) || File.Exists(ActivePath);
            if (exist && !EditorUtility.DisplayDialog("PLP scenes",
                    "Menu, Passive and Active already exist. Replace them with new copies of SampleScene? "
                    + "Changes made in those scenes will be lost.", "Replace", "Cancel"))
            {
                return;
            }
            Debug.Log(Build(true));
        }

        [MenuItem("PLP/Scenes/2 - Build list: Menu, Passive, Active", priority = 2)]
        private static void BuildListFromMenu()
        {
            SetBuildList();
            Debug.Log(Prefix + "build list: " + string.Join(", ", EditorBuildSettings.scenes.Select(s => s.path)));
        }

        /// <summary>Creates the three scenes and sets the build list (also from execute_code).</summary>
        /// <param name="overwrite">True = replace scenes that already exist.</param>
        /// <returns>What was done, one line per step (lines starting with "ERROR" if something is wrong).</returns>
        public static string Build(bool overwrite)
        {
            var report = new List<string>();
            if (EditorApplication.isPlayingOrWillChangePlaymode)
            {
                return Prefix + "ERROR: stop Play first";
            }
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                if (SceneManager.GetSceneAt(i).isDirty)
                {
                    return Prefix + $"ERROR: scene {SceneManager.GetSceneAt(i).name} has unsaved changes: save or discard them first";
                }
            }
            if (!File.Exists(SourcePath))
            {
                return Prefix + $"ERROR: {SourcePath} not found";
            }
            foreach (string path in new[] { MenuPath, PassivePath, ActivePath })
            {
                if (!File.Exists(path))
                {
                    continue;
                }
                if (!overwrite)
                {
                    return Prefix + $"ERROR: {path} already exists";
                }
                AssetDatabase.DeleteAsset(path);
            }
            try
            {
                CopyAndSetUp(PassivePath, SetUpPassive, report);
                CopyAndSetUp(ActivePath, SetUpActive, report);
                CopyAndSetUp(MenuPath, SetUpMenu, report);
            }
            catch (Exception error)     // any failure (also a missing object = NullReferenceException)
            {
                // no half-built scene may stay: the build step would ship it (for example a "Menu" that is still the
                // passive app). The open scene is discarded without saving and the three scenes are removed.
                report.Add($"ERROR: {error.GetType().Name}: {error.Message}");
                EditorSceneManager.OpenScene(SourcePath, OpenSceneMode.Single);
                foreach (string path in new[] { MenuPath, PassivePath, ActivePath })
                {
                    if (File.Exists(path))
                    {
                        AssetDatabase.DeleteAsset(path);
                        report.Add("removed the partly built " + path);
                    }
                }
                Debug.LogException(error);
                return Prefix + string.Join("\n", report);
            }
            SetBuildList();
            report.Add("build list: " + string.Join(", ", EditorBuildSettings.scenes.Select(s => s.path)));
            return Prefix + "scenes created\n" + string.Join("\n", report);
        }

        /// <summary>Build list: Menu (first, the app starts there), Passive, Active. SampleScene is left out.</summary>
        public static void SetBuildList()
        {
            EditorBuildSettings.scenes = new[]
            {
                new EditorBuildSettingsScene(MenuPath, true),
                new EditorBuildSettingsScene(PassivePath, true),
                new EditorBuildSettingsScene(ActivePath, true),
            };
            AssetDatabase.SaveAssets();
        }

        private static void CopyAndSetUp(string path, Action<Scene, List<string>> setUp, List<string> report)
        {
            if (!AssetDatabase.CopyAsset(SourcePath, path))
            {
                throw new InvalidOperationException($"copy {SourcePath} -> {path} failed");
            }
            Scene scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            report.Add($"--- {path}");
            UnpackPanel(scene, report);
            setUp(scene, report);
            RecordChanges(scene);
            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene))
            {
                throw new InvalidOperationException($"{path} not saved");
            }
        }

        // ---------------------------------------------------------------- Passive

        private static void SetUpPassive(Scene scene, List<string> report)
        {
            PassiveHeadset passive = Required<PassiveHeadset>(scene);
            passive.gameObject.SetActive(true);
            var settings = new SerializedObject(passive);
            settings.FindProperty("mostraPulsanteMenu").boolValue = true;
            settings.FindProperty("altezzaPannello").floatValue = PanelLayout.HeightM;
            settings.ApplyModifiedPropertiesWithoutUndo();
            HandTracking active = Find<HandTracking>(scene);
            if (active != null)
            {
                active.enabled = false;
            }
            Transform panel = (Transform)settings.FindProperty("pannello").objectReferenceValue;
            if (panel == null)
            {
                throw new InvalidOperationException("VISORE PASSIVO has no panel reference");
            }
            SetUpBackButton(panel, report);
            Delete(scene, "StartMenu", report);
            report.Add($"VISORE PASSIVO on, Menu button shown, panel height {PanelLayout.HeightM:0.00} m; HandTracking "
                       + (active != null ? "off" : "not found"));
        }

        // ---------------------------------------------------------------- Active

        private static void SetUpActive(Scene scene, List<string> report)
        {
            PassiveHeadset passive = Find<PassiveHeadset>(scene);
            if (passive != null)
            {
                passive.gameObject.SetActive(false);
            }
            HandTracking active = Required<HandTracking>(scene);
            active.enabled = true;
            ManoRealisticaAttiva hand = Find<ManoRealisticaAttiva>(scene);
            if (hand != null)
            {
                hand.enabled = true;
                var handSettings = new SerializedObject(hand);
                handSettings.FindProperty("usaManoRealistica").boolValue = true;
                handSettings.ApplyModifiedPropertiesWithoutUndo();
            }
            Transform panel = RequiredPath(scene, PanelPath);
            SetUpBackButton(panel, report);
            Delete(scene, "StartMenu", report);

            var host = new GameObject("ACTIVE MODE PANEL");
            SceneManager.MoveGameObjectToScene(host, scene);
            var activePanel = host.AddComponent<ActiveModePanel>();
            var title = panel.Find("TitleBar/Title").GetComponent<TMP_Text>();
            var panelSettings = new SerializedObject(activePanel);
            panelSettings.FindProperty("panel").objectReferenceValue = panel;
            panelSettings.FindProperty("title").objectReferenceValue = title;
            panelSettings.ApplyModifiedPropertiesWithoutUndo();
            for (int i = 1; i <= 6; i++)
            {
                var button = panel.Find($"ContentBackPlate/ButtonEx{i}").GetComponent<Interactable>();
                UnityEventTools.AddIntPersistentListener(button.OnClick, activePanel.ShowExercise, i);
                EditorUtility.SetDirty(button);
            }
            LayOutActiveTitle(panel, title);
            title.text = panelSettings.FindProperty("idleTitle").stringValue;
            report.Add("HandTracking on, VISORE PASSIVO off, realistic hand of the active version "
                       + (hand != null ? "on" : "NOT FOUND") + ", Menu button, English title (ACTIVE MODE PANEL)");
        }

        // The title between the Menu button (left) and the feedback square / Follow Me (right), as in the passive panel
        private static void LayOutActiveTitle(Transform panel, TMP_Text title)
        {
            if (!PanelLayout.TryGetTitleBar(panel, out TitleBarBox bar))
            {
                return;
            }
            float left = bar.Left + PanelLayout.Margin;
            Transform exit = panel.Find("TitleBar/ButtonExit");
            if (exit != null)
            {
                left = panel.InverseTransformPoint(exit.position).x + PanelLayout.HalfWidth(panel, exit) + PanelLayout.Margin;
            }
            float right = bar.Right - PanelLayout.Margin;
            var square = panel.Find("TitleBar/FeedbackImg/ImagePositive") as RectTransform;
            if (square != null)
            {
                Vector3 c1 = panel.InverseTransformPoint(square.TransformPoint(square.rect.min));
                Vector3 c2 = panel.InverseTransformPoint(square.TransformPoint(square.rect.max));
                right = Mathf.Min(right, Mathf.Min(c1.x, c2.x) - PanelLayout.Margin);
            }
            Transform follow = panel.Find("TitleBar/Buttons/FollowMeButton");
            if (follow != null)
            {
                float edge = panel.InverseTransformPoint(follow.position).x - PanelLayout.HalfWidth(panel, follow);
                right = Mathf.Min(right, edge - PanelLayout.Margin);
            }
            float z = panel.InverseTransformPoint(title.transform.position).z;
            PanelLayout.PlaceText(panel, title, new Vector3((left + right) / 2f, bar.Centre.y, z), right - left,
                                  bar.Height - 2f * 0.004f);
            StyleTitle(title, TextAlignmentOptions.MidlineLeft);
        }

        // ---------------------------------------------------------------- Menu

        private static void SetUpMenu(Scene scene, List<string> report)
        {
            Transform panel = RequiredPath(scene, PanelPath);
            // the two apps and their hands are not needed in the menu
            foreach (PassiveHeadset passive in FindAll<PassiveHeadset>(scene))
            {
                DeleteObject(passive.gameObject, report);
            }
            foreach (HandTracking active in FindAll<HandTracking>(scene))
            {
                DeleteObject(active.gameObject, report);
            }
            foreach (ManoRealisticaAttiva hand in FindAll<ManoRealisticaAttiva>(scene))
            {
                DeleteObject(hand.gameObject, report);
            }
            foreach (string name in new[] { "MANO REALISTICA", "MODEL", "StartMenu", "Plane (1)" })
            {
                Delete(scene, name, report);
            }
            foreach (string path in new[]
                     {
                         "LeftHand", "TitleBar/FeedbackImg", "TitleBar/ButtonExit", "TitleBar/Buttons",
                         "ContentBackPlate/ButtonEx1", "ContentBackPlate/ButtonEx4", "ContentBackPlate/ButtonEx6",
                         "ContentBackPlate/Text/Text (TMP)", "ContentBackPlate/Text/Text (TMP) (3)",
                         "ContentBackPlate/Text/Text (TMP) (5)",
                     })
            {
                Transform part = panel.Find(path);
                if (part != null)
                {
                    DeleteObject(part.gameObject, report);
                }
            }
            panel.name = "ModeMenu";
            Transform activeButton = Rename(panel, "ContentBackPlate/ButtonEx2", "ActiveButton");
            Transform passiveButton = Rename(panel, "ContentBackPlate/ButtonEx3", "PassiveButton");
            Transform exitButton = Rename(panel, "ContentBackPlate/ButtonEx5", "ExitButton");
            TMP_Text activeLabel = Label(panel, "Text (TMP) (1)", "ActiveLabel", "ACTIVE");
            TMP_Text passiveLabel = Label(panel, "Text (TMP) (2)", "PassiveLabel", "PASSIVE");
            TMP_Text exitLabel = Label(panel, "Text (TMP) (4)", "ExitLabel", "EXIT");

            var host = new GameObject("MAIN MENU");
            SceneManager.MoveGameObjectToScene(host, scene);
            var menu = host.AddComponent<MainMenu>();
            var settings = new SerializedObject(menu);
            settings.FindProperty("panel").objectReferenceValue = panel;
            settings.FindProperty("activeButton").objectReferenceValue = activeButton.GetComponent<ButtonConfigHelper>();
            settings.FindProperty("passiveButton").objectReferenceValue = passiveButton.GetComponent<ButtonConfigHelper>();
            settings.FindProperty("exitButton").objectReferenceValue = exitButton.GetComponent<ButtonConfigHelper>();
            settings.ApplyModifiedPropertiesWithoutUndo();
            ReplaceClick(activeButton, menu.OpenActive);
            ReplaceClick(passiveButton, menu.OpenPassive);
            ReplaceClick(exitButton, menu.ExitApp);

            LayOutMenu(panel, new[] { activeButton, passiveButton, exitButton },
                       new[] { activeLabel, passiveLabel, exitLabel });
            report.Add("panel ModeMenu: title, subtitle, ACTIVE / PASSIVE / EXIT -> MAIN MENU (MainMenu)");
        }

        // Title across the bar, subtitle under it, the three buttons in a row under the subtitle (like the passive choice)
        private static void LayOutMenu(Transform panel, Transform[] buttons, TMP_Text[] labels)
        {
            if (!PanelLayout.TryGetTitleBar(panel, out TitleBarBox bar))
            {
                throw new InvalidOperationException("TitleBar/BackPlate not found on the menu panel");
            }
            var title = panel.Find("TitleBar/Title").GetComponent<TMP_Text>();
            float z = panel.InverseTransformPoint(title.transform.position).z;
            float width = bar.Right - bar.Left;
            PanelLayout.PlaceText(panel, title, new Vector3(bar.Centre.x, bar.Centre.y, z), width - 2f * PanelLayout.Margin,
                                  bar.Height - 2f * 0.004f);
            StyleTitle(title, TextAlignmentOptions.Center);
            title.text = MenuTitle;

            GameObject copy = Object.Instantiate(title.gameObject, title.transform.parent, false);
            copy.name = "Subtitle";
            var subtitle = copy.GetComponent<TMP_Text>();
            subtitle.enableAutoSizing = false;
            subtitle.fontSize = title.fontSizeMax * SubtitleSize;
            subtitle.alignment = TextAlignmentOptions.Center;
            subtitle.enableWordWrapping = true;
            subtitle.overflowMode = TextOverflowModes.Ellipsis;
            subtitle.color = SubtitleColour;
            subtitle.text = MenuSubtitle;
            float subtitleBottom = bar.Bottom - BelowBar - SubtitleHeight;
            PanelLayout.PlaceText(panel, subtitle, new Vector3(bar.Centre.x, bar.Bottom - BelowBar - SubtitleHeight / 2f, z),
                                  width, SubtitleHeight);

            // the plate behind the buttons goes up (with buttons and labels) so that the row is under the subtitle
            float row = subtitleBottom - BelowSubtitle - ButtonRadius;
            Transform plate = panel.Find("ContentBackPlate");
            float now = panel.InverseTransformPoint(buttons[1].position).y;
            plate.position += panel.TransformVector(new Vector3(0f, row - now, 0f));
            for (int n = 0; n < buttons.Length; n++)
            {
                float x = bar.Centre.x + (n - 1) * ButtonStep;
                float dx = x - panel.InverseTransformPoint(buttons[n].position).x;
                buttons[n].position += panel.TransformVector(new Vector3(dx, 0f, 0f));
                // the label centred under its button (the old labels were left-aligned boxes). Moved through
                // anchoredPosition: a change of RectTransform.position made here was not kept in the saved scene (23/11)
                RectTransform box = labels[n].rectTransform;
                labels[n].alignment = TextAlignmentOptions.Top;
                float labelX = panel.InverseTransformPoint(box.TransformPoint(box.rect.center)).x;
                Vector3 shift = box.parent.InverseTransformVector(panel.TransformVector(new Vector3(x - labelX, 0f, 0f)));
                box.anchoredPosition += new Vector2(shift.x, shift.y);
            }
        }

        // ---------------------------------------------------------------- shared

        // The panel is an instance of an MRTK prefab: values changed by a script on a prefab instance (texts,
        // positions, names) are NOT saved unless recorded one by one, and are lost when the scene is reopened (seen on
        // 23/11: title and "Menu" label empty after reopening). Unpacked, the panel becomes plain scene objects with the
        // same values, and every change is saved. SampleScene keeps its link to the prefab.
        private static void UnpackPanel(Scene scene, List<string> report)
        {
            Transform panel = RequiredPath(scene, PanelPath);
            GameObject root = PrefabUtility.GetOutermostPrefabInstanceRoot(panel.gameObject);
            if (root == null)
            {
                return;
            }
            PrefabUtility.UnpackPrefabInstance(root, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            report.Add($"panel prefab instance {root.name} unpacked");
        }

        // The round buttons stay instances of the MRTK button prefab (they were added to the panel as separate
        // instances, so unpacking the panel does not unpack them): every change made here on them (label text and
        // visibility, names, positions) must be recorded as a prefab override, otherwise it is lost on save
        private static void RecordChanges(Scene scene)
        {
            foreach (Transform item in FindAll<Transform>(scene))
            {
                GameObject owner = item.gameObject;
                bool instance = PrefabUtility.IsPartOfPrefabInstance(owner);
                foreach (Component component in owner.GetComponents<Component>())
                {
                    if (component == null)
                    {
                        continue;       // missing script (the old example hand has one)
                    }
                    EditorUtility.SetDirty(component);
                    if (instance)
                    {
                        PrefabUtility.RecordPrefabInstancePropertyModifications(component);
                    }
                }
                if (instance)
                {
                    PrefabUtility.RecordPrefabInstancePropertyModifications(owner);
                }
            }
        }

        // The old exit button of the active app becomes "Menu": old commands removed, OnClick -> BackToMenuButton.GoToMenu
        private static void SetUpBackButton(Transform panel, List<string> report)
        {
            Transform exit = panel.Find("TitleBar/ButtonExit");
            if (exit == null)
            {
                throw new InvalidOperationException("TitleBar/ButtonExit not found on the panel");
            }
            BackToMenuButton back = exit.GetComponent<BackToMenuButton>() ?? exit.gameObject.AddComponent<BackToMenuButton>();
            ReplaceClick(exit, back.GoToMenu);
            // label shown in the Editor too (the icon is set at start: MRTK keeps it in a material property block)
            ButtonLook.Apply(exit.GetComponent<ButtonConfigHelper>(), "Menu", null);
            report.Add("ButtonExit -> Menu button (BackToMenuButton.GoToMenu)");
        }

        private static void ReplaceClick(Transform button, UnityAction action)
        {
            var interactable = button.GetComponent<Interactable>();
            if (interactable == null)
            {
                throw new InvalidOperationException($"{button.name} has no Interactable");
            }
            UnityEvent click = interactable.OnClick;
            for (int i = click.GetPersistentEventCount() - 1; i >= 0; i--)
            {
                UnityEventTools.RemovePersistentListener(click, i);
            }
            UnityEventTools.AddPersistentListener(click, action);
            EditorUtility.SetDirty(interactable);
        }

        private static void StyleTitle(TMP_Text title, TextAlignmentOptions alignment)
        {
            float size = title.enableAutoSizing ? title.fontSizeMax : title.fontSize;
            title.alignment = alignment;
            title.enableWordWrapping = true;
            title.overflowMode = TextOverflowModes.Ellipsis;
            title.fontSize = size;
            title.fontSizeMax = size;
            title.fontSizeMin = size * TitleMinimum;
            title.enableAutoSizing = true;
        }

        private static Transform Rename(Transform panel, string path, string name)
        {
            Transform part = panel.Find(path);
            if (part == null)
            {
                throw new InvalidOperationException(path + " not found on the menu panel");
            }
            part.name = name;
            return part;
        }

        private static TMP_Text Label(Transform panel, string oldName, string name, string text)
        {
            Transform part = Rename(panel, "ContentBackPlate/Text/" + oldName, name);
            var label = part.GetComponent<TMP_Text>();
            label.text = text;
            label.enableWordWrapping = false;
            return label;
        }

        private static T Required<T>(Scene scene) where T : Component
        {
            T found = Find<T>(scene);
            if (found == null)
            {
                throw new InvalidOperationException($"{typeof(T).Name} not found in {scene.name}");
            }
            return found;
        }

        private static T Find<T>(Scene scene) where T : Component => FindAll<T>(scene).FirstOrDefault();

        private static IEnumerable<T> FindAll<T>(Scene scene) where T : Component
        {
            return scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<T>(true)).ToList();
        }

        // Like GameObject.Find("A/B"): "A" can be at any depth; finds switched-off objects too
        private static Transform RequiredPath(Scene scene, string path)
        {
            int slash = path.IndexOf('/');
            string first = slash < 0 ? path : path.Substring(0, slash);
            foreach (Transform candidate in FindAll<Transform>(scene))
            {
                if (candidate.name != first)
                {
                    continue;
                }
                Transform found = slash < 0 ? candidate : candidate.Find(path.Substring(slash + 1));
                if (found != null)
                {
                    return found;
                }
            }
            throw new InvalidOperationException($"{path} not found in {scene.name}");
        }

        private static void Delete(Scene scene, string name, List<string> report)
        {
            foreach (Transform found in FindAll<Transform>(scene).Where(t => t != null && t.name == name).ToList())
            {
                if (found != null)
                {
                    DeleteObject(found.gameObject, report);
                }
            }
        }

        private static void DeleteObject(GameObject target, List<string> report)
        {
            report.Add("removed " + target.name);
            Object.DestroyImmediate(target);
        }
    }
}
