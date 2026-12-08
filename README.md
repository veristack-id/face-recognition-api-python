# Face recognition API examples for Python: face matching, 1:N face search and liveness detection

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
[![API docs](https://img.shields.io/badge/docs-veristack.id-155737)](https://veristack.id/docs?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=badge#face)

Runnable Python examples and a browser demo for the [Veristack face recognition API](https://veristack.id/apis/face-matching?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=intro). Compare two faces (1:1 face matching / face verification), find a face in a gallery (1:N face search with reusable face templates), and detect photo, screen and mask spoofs with face liveness detection. Python 3.9+, only `requests`.

**[Get an API key](https://veristack.id/get-api-key?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=quicklinks)** |
**[API reference](https://veristack.id/docs?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=quicklinks#face)** |
**[Try it in the browser](https://veristack.id/playground?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=quicklinks)** |
**[Step-by-step guide](https://veristack.id/guides/face-liveness-python?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=quicklinks)**

| Endpoint | What it does | Client method |
|---|---|---|
| `POST /face/compare` | Similarity (0-1) between every face in two images | `compare_faces(a, b)`, `compare_faces_base64()` |
| `POST /face/templates` | A reusable template for every face in one image | `face_templates(img)` |
| `POST /face/match` | Compares one template with a list of templates | `match_faces(probe, gallery)` |
| `POST /liveness/check` | Tells a live person from a photo, screen or mask | `check_liveness(img)`, `check_liveness_base64()` |

## Setup

```bash
python -m venv .venv && .venv\Scripts\activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                              # macOS/Linux: cp; then set VERISTACK_API_KEY
```

## Command-line examples

With no arguments, each script uses the photos in `samples/`.

```bash
python examples/compare.py                              # same person, two photos
python examples/compare.py id_portrait.jpg selfie.jpg

python examples/enroll.py                               # templates for the samples -> out/gallery.json
python examples/enroll.py --name alice alice1.jpg alice2.jpg
python examples/search.py probe.jpg --top 5             # rank out/gallery.json against the probe

python examples/liveness.py                             # checks every liveness-*.jpg sample
python examples/selfie_check.py selfie.jpg id_portrait.jpg   # liveness first, then match
```

`enroll.py` and `search.py` show what templates are for. You extract a template once and store
it. Later searches only send the new probe image and one `/face/match` call.

## Browser demo

```bash
python web/server.py      # http://localhost:3041
```

It has three tabs. **Compare** draws face boxes with scores and has a threshold slider.
**Search** ranks a gallery against a probe. **Liveness** shows the score and a capture report.
`web/server.py` uses only the standard library plus `requests`. It serves the page and forwards
the four face endpoints, adding `X-API-Key` on the server, so the key never reaches the browser.
The page itself (`web/public/`) is HTML and JavaScript, as browser code has to be.

## Using the client

```python
from veristack import Veristack, VeristackError, THRESHOLDS, face_issues

vs = Veristack(api_key="...")
try:
    res = vs.compare_faces("id_portrait.jpg", "selfie.jpg")   # paths, bytes or file objects
    same = any(r["similarity"] >= THRESHOLDS["similarity"] for r in res["results"])
    retake = face_issues(res["faces2"][0])                     # e.g. ["head turned", "bad lighting"]
except VeristackError as e:
    if e.status == 402:
        print("Top up:", e.body.get("required_usd"))
    else:
        raise
```

## Notes

- Suggested starting thresholds: similarity **0.67**, liveness **0.7**. The API returns scores, not decisions.
- When a capture is poor (turned head, covered face, small face), ask for a new photo before you trust the score.
- Errors: `401` means a bad key, `402` means the balance is too low, `502` means the engine is unreachable.

The `person-*.jpg` photos come from Wikimedia Commons under CC BY-SA. See `samples/ATTRIBUTION.txt`.

## Learn more

- [Product page](https://veristack.id/apis/face-matching?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=learn-more)
- [Guide: Face liveness detection in Python](https://veristack.id/guides/face-liveness-python?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=learn-more)
- [Face Liveness API](https://veristack.id/apis/face-liveness?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=learn-more)
- [KYC onboarding use case](https://veristack.id/use-cases/kyc-onboarding?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=learn-more)
- [Age verification use case](https://veristack.id/use-cases/age-verification?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=learn-more)
- [API reference](https://veristack.id/docs?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=learn-more#face)
- [Pricing](https://veristack.id/pricing?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=learn-more)

## Other Veristack examples

- [Face recognition (JavaScript)](https://github.com/veristack-ai/face-recognition-api-javascript)
- [ID document verification (JavaScript)](https://github.com/veristack-ai/id-document-verification-api-javascript)
- [ID document verification (Python)](https://github.com/veristack-ai/id-document-verification-api-python)
- [Synthetic test documents (JavaScript)](https://github.com/veristack-ai/synthetic-test-documents-api-javascript)
- [Synthetic test documents (Python)](https://github.com/veristack-ai/synthetic-test-documents-api-python)

## About Veristack

[Veristack](https://veristack.id/?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=about) provides developer APIs for face recognition, face liveness,
ID document verification and synthetic test documents, all behind one API key.
Questions or integration help: [veristack.id](https://veristack.id/?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=contact).
