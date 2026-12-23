// ACTIVEMODEPANEL.CS - Title and position of the panel in the Active scene
// ======================================================================
// The active headset (HandTracking) keeps its panel as it was: six exercise buttons
// (Ex1-Ex6), the coloured feedback square, the example hand, Follow Me and the panel that
// can be grabbed and moved. This component only adds:
//   - an English title: "Active mode: choose an exercise", then the chosen exercise
//     ("Ex 1: Thumb to index finger", the same names as the passive panel). The six
//     buttons call ShowExercise(n) next to HandTracking.SetExercise(n) (wired in the scene
//     by AppScenesBuilder.cs, visible in the Inspector);
//   - when the scene starts, the panel is put once in front of the eyes, at the same height
//     as the passive panel (title bar 0.10 m above the line of sight at 1 m). Before, it
//     stayed at a fixed point of the room (about 1.4 m from the floor), which can be out of
//     view when the patient arrives from the menu facing elsewhere or sitting. After that
//     second it stays still: it can be grabbed or made to follow with Follow Me, as before;
//   - the mirror of the active version follows the head again. HandTracking and
//     ManoRealisticaAttiva mirror the healthy hand across the world plane x = 0, which is the
//     vertical plane through the head when the app STARTED (OpenXR keeps that origin across
//     scene loads). When the app started directly in active mode that was the patient's body
//     plane; now the patient may have turned between the start (menu) and this scene. So on
//     the first tracked frame the MRTK playspace is turned and moved once, so that the head is
//     at x = 0 looking along +z: the same situation as an app that starts in active mode now.

using Com.TreDLab.VisorePassivo;
using Microsoft.MixedReality.Toolkit;
using TMPro;
using UnityEngine;

namespace Com.TreDLab.Scenes
{
    /// <summary>English title and initial position of the active panel.</summary>
    [DisallowMultipleComponent]
    public sealed class ActiveModePanel : MonoBehaviour
    {
        [Tooltip("The panel root (Menus/ExercisesMenu)")]
        [SerializeField] private Transform panel;
        [Tooltip("The panel title (TitleBar/Title)")]
        [SerializeField] private TMP_Text title;
        [SerializeField] private string idleTitle = "Active mode: choose an exercise";
        [Tooltip("Yes = when the scene starts the panel goes in front of the eyes, then stays still")]
        [SerializeField] private bool placeInFrontAtStart = true;
        [Tooltip("For how long the panel is kept in front of the eyes at start (the head tracking can settle in "
                 + "the first frames after the scene change)")]
        [Min(0f)] [SerializeField] private float placementSeconds = 1f;
        [Tooltip("Yes = at start the playspace is aligned so that the head is at x = 0 looking along +z: the mirror plane "
                 + "of the active version (world x = 0) passes through the head when this scene starts, not when the "
                 + "app started")]
        [SerializeField] private bool alignMirrorToHead = true;

        private const string Prefix = "[ActiveModePanel] ";
        private const float MinimumHorizontal = 0.1f;   // looking almost straight up or down the heading is unreliable

        private PannelloCheSegue placement;
        private float remainingSeconds;
        private Transform head;
        private bool aligned;

        /// <summary>Shows the chosen exercise in the title (button numbering: 1-6).</summary>
        public void ShowExercise(int number)
        {
            if (title != null)
            {
                // the passive panel numbers the exercises from 0 (server numbering)
                title.text = $"Ex {number}: {PannelloVisore.NomeEsercizio(number - 1)}";
            }
        }

        private void Start()
        {
            if (title != null)
            {
                title.text = idleTitle;
            }
            if (placeInFrontAtStart && panel != null)
            {
                placement = new PannelloCheSegue(panel, PanelLayout.TitleBarCentre(panel), PanelLayout.GazeSettings());
                remainingSeconds = placementSeconds;
            }
        }

        private void Update()
        {
            bool placing = placement != null && remainingSeconds > 0f;
            if (!placing && (aligned || !alignMirrorToHead))
            {
                return;
            }
            if (head == null && Camera.main != null)
            {
                head = Camera.main.transform;
            }
            if (head == null)
            {
                return;
            }
            if (alignMirrorToHead && !aligned)
            {
                aligned = AlignPlayspaceToHead();
            }
            if (placing)
            {
                // Ricentra at every frame: the panel is put in front of the eyes (it never starts following the gaze)
                placement.Ricentra();
                placement.Aggiorna(head, Time.unscaledDeltaTime);
                remainingSeconds -= Time.unscaledDeltaTime;
            }
        }

        // Turns the playspace about the vertical axis through the head and moves it horizontally, so that the head ends
        // at x = z = 0 (height unchanged) looking along +z. The camera and the tracked hands are children of the playspace
        // (MRTK applies it to the hand joints), so the healthy hand keeps its place relative to the head. Returns false
        // until there is a tracked head pose with a usable heading (then it is retried at the next frame).
        private bool AlignPlayspaceToHead()
        {
            if (head.localPosition == Vector3.zero && head.localRotation == Quaternion.identity)
            {
                return false;       // no tracking yet (or the Editor without a headset: nothing to align)
            }
            Vector3 forward = head.forward;
            if (new Vector2(forward.x, forward.z).magnitude < MinimumHorizontal)
            {
                return false;
            }
            Transform space = MixedRealityPlayspace.Transform;
            if (space == null || !head.IsChildOf(space))
            {
                Debug.LogWarning(Prefix + "camera not under the MRTK playspace: mirror plane left at the app start");
                return true;
            }
            float yaw = Mathf.Atan2(forward.x, forward.z) * Mathf.Rad2Deg;
            Vector3 headPosition = head.position;
            Quaternion turn = Quaternion.Euler(0f, -yaw, 0f);
            space.SetPositionAndRotation(turn * (space.position - headPosition) + new Vector3(0f, headPosition.y, 0f),
                                         turn * space.rotation);
            Debug.Log(Prefix + $"mirror plane through the head: playspace turned by {-yaw:0.0} degrees, head moved from "
                      + $"x {headPosition.x:0.000} z {headPosition.z:0.000} m to x = z = 0");
            return true;
        }
    }
}
