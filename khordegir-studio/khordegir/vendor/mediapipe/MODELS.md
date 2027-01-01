# Person-segmentation models (vendored, offline — no network at run time)

The three person models are Google MediaPipe Image Segmenter models and the face model a MediaPipe Face Detector model (from `storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/latest/`), all **Apache License 2.0** (see `LICENSE` here, and the model cards).
Byte-identical to the files Google serves from `storage.googleapis.com/mediapipe-models/image_segmenter/…/latest/`
(mirrored at https://huggingface.co/litert-community). Checked by `tests/test_presenter_ml_matte.py`.

| File | Model | Input | Size | SHA-256 | Used for |
|---|---|---|---|---|---|
| `selfie_segmenter_landscape.tflite` | SelfieSegmenter (landscape), float16 | 144×256 | 250 177 B | `490e9ea734313e0de10fa0cd9e3c6133e36ea4db2b7a49bde9ef019f72796b8e` | live default ("Fast", the model class Google Meet's blur uses) |
| `selfie_segmenter.tflite` | SelfieSegmenter (square), float16 | 256×256 | 249 537 B | `191ac9529ae506ee0beefa6b2c945a172dab9d07d1e802a290a4e4038226658b` | "Balanced" |
| `blaze_face_short_range.tflite` | BlazeFace short range (face detector, P12), float16 | 128×128 | 229 746 B | `b4578f35940bf5a1a655214a1cce5cab13eba73c1297cd78e1a04c2380b0152f` | the face guard: his face oval is never cut (every 4th frame, CPU) |
| `selfie_multiclass_256x256.tflite` | SelfieMulticlass (hair / skin / clothes / others), float32 | 256×256 | 16 371 837 B | `c6748b1253a99067ef71f7e26ca71096cd449baefa8f101900ea23016507e0e0` | "Best" (hair), GPU delegate when available |

Model cards: https://huggingface.co/litert-community/MediaPipe-ImageSegmenter-Selfie-Square ·
https://huggingface.co/litert-community/MediaPipe-ImageSegmenter-Selfie-Landscape ·
https://huggingface.co/litert-community/MediaPipe-ImageSegmenter-Selfie-Multiclass (all `License: apache-2.0`).
