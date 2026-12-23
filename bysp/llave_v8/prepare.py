from pathlib import Path
import cv2, numpy as np, json
import onnxruntime as ort

ort.disable_telemetry_events()
opts = ort.SessionOptions()
opts.intra_op_num_threads = 2
cv2.setNumThreads(2)
det = cv2.FaceDetectorYN.create("yunet.onnx", "", (960, 540), 0.53)
net = ort.InferenceSession(
    "u2netp.onnx", sess_options=opts, providers=["CPUExecutionProvider"]
)
d = Path("scene8")
data = {}
for i in range(36):
    a = cv2.imread(str(d / f"{i//4}.png"))
    h, w = [z // 2 for z in a.shape[:2]]
    y, x = i // 2 % 2 * h, i % 2 * w
    a = cv2.resize(
        a[y + 3 : y + h - 3, x + 3 : x + w - 3],
        (960, 540),
        interpolation=cv2.INTER_CUBIC,
    )
    f = det.detect(a)[1]
    faces = (
        sorted([v[:14].round(2).tolist() for v in f if v[3] > 85], key=lambda v: v[0])
        if f is not None
        else []
    )
    data[i] = faces
    z = (cv2.resize(a, (320, 320))[:, :, ::-1] / 255.0 - [0.485, 0.456, 0.406]) / [
        0.229,
        0.224,
        0.225,
    ]
    m = net.run(
        None, {net.get_inputs()[0].name: z.transpose(2, 0, 1)[None].astype("f")}
    )[0].squeeze()
    m = (m - m.min()) / (np.ptp(m) + 1e-8)
    np.savez_compressed(d / f"scan{i}.npz", mask=(255 * m).astype("u1"))
    print(i, [(int(x[0]), int(x[1]), int(x[3])) for x in faces], flush=True)
json.dump(data, open(d / "cast.json", "w"))
