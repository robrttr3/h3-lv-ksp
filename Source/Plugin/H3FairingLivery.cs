using UnityEngine;

namespace H3LaunchVehicle
{
    public sealed class H3FairingLivery : PartModule
    {
        [KSPField]
        public string liveryPath = "";

        [KSPField]
        public string shellRenderer = "";

        private ModulePartVariants variants;
        private string appliedVariant;
        private bool shellChanged = true;

        public override void OnStartFinished(StartState state)
        {
            base.OnStartFinished(state);
            if (!HighLogic.LoadedSceneIsEditor && !HighLogic.LoadedSceneIsFlight) return;

            variants = part.FindModuleImplementing<ModulePartVariants>();
            ApplyLivery();
        }

        [KSPEvent]
        public void OnPartModelChanged()
        {
            shellChanged = true;
        }

        private void LateUpdate()
        {
            ApplyLivery();
        }

        private void ApplyLivery()
        {
            if (variants == null || variants.SelectedVariant == null) return;

            string variant = variants.SelectedVariant.Name;
            if (!shellChanged && appliedVariant == variant) return;
            shellChanged = false;
            appliedVariant = variant;

            Transform model = part.transform.Find("model");
            if (model == null) return;

            Texture2D texture = GameDatabase.Instance.GetTexture(liveryPath + variant, false);
            if (texture == null)
                texture = GameDatabase.Instance.GetTexture(liveryPath + "standard", false);
            if (texture == null) return;

            // SAF clones the half-shell and keeps those renderer names on both copies.
            foreach (MeshRenderer renderer in model.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (renderer.gameObject.name == shellRenderer)
                    renderer.material.mainTexture = texture;
            }
        }
    }
}
