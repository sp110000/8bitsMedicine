import mediapipe as mp, cv2, numpy as np, sys
from mediapipe.tasks.python import vision

det = vision.FaceLandmarker.create_from_options(
    vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path="face.task"),
        min_face_detection_confidence=0.32,
        min_face_presence_confidence=0.32,
    )
)
for i, a in enumerate(
    [
        q
        for f in ["key.png", "key2.png"]
        for h in np.vsplit(cv2.imread(f)[:, :940], 2)
        for q in np.hsplit(h, 2)
    ]
    + [cv2.imread(sys.argv[1])]
):
    cv2.imwrite(f"out/p{i}.png", a)
    if i in [1, 2, 4, 6, 8]:
        r = det.detect(
            mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=cv2.cvtColor(a, cv2.COLOR_BGR2RGB),
            )
        )
        if r.face_landmarks:
            v = np.array(
                [
                    (p.x * a.shape[1], p.y * a.shape[0], p.z * a.shape[1])
                    for p in r.face_landmarks[0][:468]
                ]
            )
            np.save(f"out/v{i}", v)
            print(i, v[13], v[14])
det.close()
