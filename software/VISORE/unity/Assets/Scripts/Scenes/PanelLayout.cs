// PANELLAYOUT.CS - Shared measures of the MRTK panel ("Menus/ExercisesMenu" of the scenes)
// ======================================================================================
// The three scenes reuse the same panel: a title bar (TitleBar/BackPlate, a unit quad),
// round MRTK buttons and TextMeshPro labels. These helpers work in the panel axes (metres,
// panel root = origin) and are used both at runtime (where to anchor the panel in front of
// the eyes) and by the Editor builder (AppScenesBuilder.cs, which lays out the Menu panel and
// the Active title once and saves them in the scenes). PannelloVisore.cs (passive panel) keeps
// its own copy of the same rules, unchanged since it was tested on the headset.

using System;
using Com.TreDLab.VisorePassivo;
using TMPro;
using UnityEngine;

namespace Com.TreDLab.Scenes
{
    /// <summary>The title bar of the panel, in the panel axes (metres).</summary>
    public struct TitleBarBox
    {
        /// <summary>Left edge (x).</summary>
        public float Left;

        /// <summary>Right edge (x).</summary>
        public float Right;

        /// <summary>Bottom edge (y).</summary>
        public float Bottom;

        /// <summary>Top edge (y).</summary>
        public float Top;

        /// <summary>Centre of the bar.</summary>
        public Vector3 Centre;

        /// <summary>Height of the bar.</summary>
        public float Height => Top - Bottom;
    }

    /// <summary>Measures and placement helpers for the MRTK panel.</summary>
    public static class PanelLayout
    {
        /// <summary>Margin inside the title bar (metres), the same as the passive panel.</summary>
        public const float Margin = 0.012f;

        /// <summary>Distance of the panel from the eyes (metres), as in the passive scene.</summary>
        public const float DistanceM = 1.0f;

        /// <summary>Centre of the title bar above the line of sight (metres): 0.10 m at 1 m = about +5.7 degrees,
        /// the same as the passive scene since 23/11 (before: 0.19 m, too high in the HoloLens 2 view).</summary>
        public const float HeightM = 0.10f;

        /// <summary>Where the panel goes in front of the eyes and when it follows the gaze ("tag-along"): the same
        /// values as the passive panel (VisorePassivo).</summary>
        public static ImpostazioniPannello GazeSettings() => new ImpostazioniPannello
        {
            Segue = true,
            DistanzaM = DistanceM,
            AltezzaM = HeightM,
            SogliaGradi = 10f,
            SogliaVerticaleGradi = 2f,
        };

        // MRTK components that let the hands grab, move or resize the panel: with a panel that follows the gaze they
        // are switched off, otherwise hand and panel would fight over the position (same list as PannelloVisore)
        private static readonly string[] Manipulators =
        {
            "ObjectManipulator", "CursorContextObjectManipulator", "BoundsControl", "NearInteractionGrabbable",
        };

        /// <summary>Finds the title bar (TitleBar/BackPlate) and measures it.</summary>
        /// <returns>False if the panel has no TitleBar/BackPlate.</returns>
        public static bool TryGetTitleBar(Transform panel, out TitleBarBox bar)
        {
            bar = default;
            Transform plate = panel != null ? panel.Find("TitleBar/BackPlate") : null;
            if (plate == null)
            {
                return false;
            }
            Vector3 a = panel.InverseTransformPoint(plate.TransformPoint(new Vector3(-0.5f, -0.5f, 0f)));
            Vector3 b = panel.InverseTransformPoint(plate.TransformPoint(new Vector3(0.5f, 0.5f, 0f)));
            bar.Left = Mathf.Min(a.x, b.x);
            bar.Right = Mathf.Max(a.x, b.x);
            bar.Bottom = Mathf.Min(a.y, b.y);
            bar.Top = Mathf.Max(a.y, b.y);
            bar.Centre = (a + b) / 2f;
            return true;
        }

        /// <summary>The point of the panel to keep in front of the eyes: the centre of the title bar.</summary>
        public static Vector3 TitleBarCentre(Transform panel)
        {
            if (TryGetTitleBar(panel, out TitleBarBox bar))
            {
                return bar.Centre;
            }
            Transform title = panel != null ? panel.Find("TitleBar/Title") : null;
            return title != null ? panel.InverseTransformPoint(title.position) : Vector3.zero;
        }

        /// <summary>Half width of a button in the panel axes, from its BoxCollider (valid also when switched off).</summary>
        public static float HalfWidth(Transform panel, Transform button, float fallback = 0.024f)
        {
            var shape = button != null ? button.GetComponent<BoxCollider>() : null;
            if (shape == null)
            {
                return fallback;
            }
            return Mathf.Abs(panel.InverseTransformVector(button.TransformVector(new Vector3(shape.size.x, 0f, 0f))).x) / 2f;
        }

        /// <summary>Moves an object so that its pivot lands on a point of the panel (keeping its depth if keepDepth).</summary>
        public static void MoveTo(Transform panel, Transform item, Vector3 panelPoint, bool keepDepth = true)
        {
            Vector3 now = panel.InverseTransformPoint(item.position);
            if (keepDepth)
            {
                panelPoint.z = now.z;
            }
            item.position += panel.TransformVector(panelPoint - now);
        }

        /// <summary>Puts a text with its centre in "centre" (panel axes) and a box as wide and tall as asked.</summary>
        public static void PlaceText(Transform panel, TMP_Text text, Vector3 centre, float width, float height)
        {
            RectTransform r = text.rectTransform;
            // how long one unit of the text is, in the panel axes, in width and in height
            float scaleX = panel.InverseTransformVector(r.TransformVector(Vector3.right)).magnitude;
            float scaleY = panel.InverseTransformVector(r.TransformVector(Vector3.up)).magnitude;
            r.pivot = new Vector2(0.5f, 0.5f);
            r.position = panel.TransformPoint(centre);
            r.sizeDelta = new Vector2(width / Mathf.Max(scaleX, 1e-6f), height / Mathf.Max(scaleY, 1e-6f));
            text.margin = Vector4.zero;
        }

        /// <summary>Switches off the components that let the hands grab or resize the panel (see Manipulators).</summary>
        public static void DisableManipulators(Transform panel)
        {
            if (panel == null)
            {
                return;
            }
            foreach (Transform part in new[] { panel, panel.Find("TitleBar") })
            {
                if (part == null)
                {
                    continue;
                }
                foreach (MonoBehaviour component in part.GetComponents<MonoBehaviour>())
                {
                    if (component != null && Array.IndexOf(Manipulators, component.GetType().Name) >= 0)
                    {
                        component.enabled = false;
                    }
                }
            }
        }
    }
}
