# video-engine

Video engine of the DocuVideo system: render pipeline (Remotion), FX scripts, render / analyze / edit /
kaggle / screenshot workflows and the render Docker image.

It is controlled by the MCP Worker in the `control-center` repo. The Worker starts the workflows here
(env `VIDEO_REPO`). Work on branch `dev`; `main` only gets checked, shipped work.

Status: being filled from `control-center` (copy first, prune after tests pass).
