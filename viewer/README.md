# enV Asset Library Viewer

A static Vite + TypeScript + Three.js catalogue deployed under the repository Pages path `/enV-assets./`.

## Development and checks

```sh
cd viewer
npm ci
npm run generate:index
npm run dev
npm run typecheck
npm run build
```

The compact `public/catalog-index.json` is generated from the audited catalog and simulation/batch manifests. The Pages workflow packages only assets referenced by Batch 6–8 records plus the full metadata files; older batches remain searchable metadata-only entries. It does not copy the 1,325-model release archive or the Batch 7 source ZIP downloads into the deployment.

GLTF/GLB and HDRI previews are loaded only after selection; Batch 6 texture maps are attached only for the selected material. Batch 7 FBX assets are listed with manifest-backed rig/action evidence and an explicit unsupported-preview fallback. Source-declared actions are not presented as verified or playable. The site's public base path and all asset URLs preserve the repository subpath.
