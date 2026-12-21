# Current repository state

This is a desktop computer-vision prototype plus a later public demo. It is not an embedded camera product.

## Worth keeping

- C++/OpenCV motion detection in `src/motion_detection/`
- Region consolidation
- YAML configuration and GoogleTest files
- Local sample frames under `public/images/frames/`

## Present, but not the new product path

- Python YOLO “bird / not bird” scripts, with model weights absent from the repo
- MongoDB and file-storage helpers
- Unsupervised clustering experiments
- Several local web servers
- A Vercel demo that serves mock pipeline data

## Gaps that matter for agents

- `README.md` still describes a Makefile that is not in the tree
- Tracking, Kalman filtering, RTSP, and ONNX are absent or only mentioned in old docs
- Integration tests contain hardcoded laptop paths
- GitHub Actions currently hides configure, build, and test failures
- The default branch history is mostly direct commits; pull requests are not yet the normal path

## Restart implication

Keep the motion core available. Do not ask an agent to modernize the whole tree in one pull request. The first product feature after this agent setup is a recorded-video visit recorder, and that work needs its own issue.
