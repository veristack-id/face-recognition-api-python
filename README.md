# Face recognition API client for Python: face verification, 1:N face search, liveness detection and age check

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
[![API docs](https://img.shields.io/badge/docs-veristack.id-155737)](https://veristack.id/docs?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=badge#face)

[![Sign in with GitHub to get a free API key](https://img.shields.io/badge/Free%20API%20key-Sign%20in%20with%20GitHub%20%E2%86%92-155737?style=for-the-badge&logo=github&logoColor=white)](https://veristack.id/api/v1/auth/github?source=gh-face-py&next=/account)

**New to Veristack?** [Sign in with GitHub](https://veristack.id/api/v1/auth/github?source=gh-face-py&next=/account) and your API key and free starting balance are ready in your account.

Python 3.9+ client and runnable scripts for the [Veristack face recognition API](https://veristack.id/apis/face-matching?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=intro), built on `requests`. Call `compare_faces()` for 1:1 face matching between two photos, enroll faces into a collection with `enroll_face()` to get 1:N face search (`search_faces()`) and face login (`verify_face()`), block photo, screen and mask spoofs with `check_liveness()`, and screen a selfie against a minimum age with `estimate_age()`. A local browser demo is included.

Looking for the Node.js version? See [face-recognition-api-javascript](https://github.com/veristack-ai/face-recognition-api-javascript).

**[Get an API key](https://veristack.id/get-api-key?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=quicklinks)** |
**[API reference](https://veristack.id/docs?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=quicklinks#face)** |
**[Try it in the browser](https://veristack.id/playground?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=quicklinks)** |
**[Step-by-step guide](https://veristack.id/guides/face-liveness-python?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=quicklinks)**

| Endpoint | What it does | Client method |
|---|---|---|
| `POST /face/compare` | Match or no match for two photos, with the similarity of the best pair of faces | `compare_faces(a, b)`, `compare_faces_base64()` |
| `POST /face/liveness` | Tells a live person from a printed photo, screen or mask | `check_liveness(img)`, `check_liveness_base64()` |
| `POST /face/age` | Passes a selfie that is clearly over a minimum age, or asks for an ID check | `estimate_age(img, minimum_age=18)` |
| `POST /collections` | Creates a collection of face templates (templates only, never images) | `create_collection(name)`, `ensure_collection(name)` |
| `POST /collections/{name}/subjects` | Enrolls one face under your own subject id | `enroll_face(name, subject_id, img)` |
| `POST /collections/{name}/search` | Finds the person in a collection (1:N) | `search_faces(name, img, top_k=5)` |
| `POST /collections/{name}/subjects/{id}/verify` | Face login: checks a photo against one enrolled person | `verify_face(name, subject_id, img)` |

Managing collections is free: `list_collections()`, `get_collection(name)`, `list_subjects(name)`,
`delete_subject(name, id)` and `delete_collection(name)`.

## Setup

Get your API key from your [Veristack account](https://veristack.id/api/v1/auth/github?source=gh-face-py&next=/account) (sign in with GitHub), then set it in `.env`.

```bash
python -m venv .venv && .venv\Scripts\activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                              # macOS/Linux: cp; then set VERISTACK_API_KEY
```

## Command-line examples

With no arguments, each script uses the photos in `samples/`.

```bash
python examples/compare.py                              # same person, two photos
python examples/compare.py id_photo.jpg selfie.jpg --threshold 0.75

python examples/liveness.py                             # checks every liveness-*.jpg sample
python examples/age.py selfie.jpg --minimum-age 21      # pass, or id_check

python examples/enroll.py                               # person-a, person-b, person-c into "examples"
python examples/enroll.py --subject user-1042 new-user.jpg
python examples/search.py person-a-2.jpg                # who is this? ranked candidates
python examples/face_login.py person-a person-a-2.jpg   # is this person-a?
python examples/manage_collections.py                   # list collections; also: subjects, remove, delete

python examples/selfie_check.py selfie.jpg id_photo.jpg # liveness first, then match
```

Enroll a face once, then search or verify against it as often as you like without sending the
enrolled photos again. Use your own opaque ids (a user id) as subject ids, never names or emails.
Pass `--collection <name>` to use a collection other than `examples`.

## Browser demo

The demo runs with your own key. If you do not have one yet, you can [get a free API key by signing in with GitHub](https://veristack.id/api/v1/auth/github?source=gh-face-py&next=/account).

```bash
python web/server.py      # http://localhost:3041
```

It has four tabs. **Compare** shows the decision and similarity and draws the matched face boxes.
**Search 1:N** enrolls a set of photos into a collection and searches it with another photo.
**Liveness** shows the decision, the score and the capture report. **Age** screens a selfie
against a minimum age. `web/server.py` uses only the standard library plus `requests`. It serves
the page and forwards only the face and collection endpoints, adding `X-API-Key` on the server,
so the key never reaches the browser. The page itself (`web/public/`) is HTML and JavaScript, as
browser code has to be.

## Using the client

```python
from veristack import Veristack, VeristackError, capture_issues

vs = Veristack(api_key="...")
try:
    live = vs.check_liveness("selfie.jpg")                     # paths, bytes or file objects
    retake = capture_issues(live["capture_checks"])            # e.g. ["move closer"]
    cmp = vs.compare_faces("id_photo.jpg", "selfie.jpg")
    passed = live["decision"] == "live" and cmp["decision"] == "match"

    vs.ensure_collection("customers")
    vs.enroll_face("customers", "user-1042", "user-1042.jpg")
    candidates = vs.search_faces("customers", "probe.jpg")["candidates"]
except VeristackError as e:
    if e.code == "insufficient_funds":                         # 402
        print("Top up:", e.body["error"].get("required_usd"))
    else:
        raise
```

## Reading the results

- Every result has a `decision`, the `policy` that was applied (`threshold` and its `source`: `vendor_default`, `configured` or `request`) and `warnings`.
- `/face/compare`: `match`, `no_match` or `no_face`. `missing` says which image had no face. `similarity` is the best pair across all faces in the two images.
- `/face/liveness`: `live`, `spoof` or `no_face`. `capture_checks` can be `None`. When it reports a poor capture, ask for a new selfie instead of rejecting the person.
- `/face/age`: `pass` (clearly above the minimum age, with a safety margin) or `id_check` (ask for a document). `estimated_age` is an estimate, never proof of age.
- A photo without a face is not an error for compare, liveness and search: they return `200` with `decision: "no_face"`. Enrolling needs exactly one face; otherwise it fails with `422 no_face`.
- The default thresholds (0.67 for matching, 0.7 for liveness) are not calibrated for your traffic. Pass your own `threshold` once you have test data.
- Errors look like `{"error": {"code", "message"}, "request_id"}` and raise `VeristackError` with `.status`, `.code` and `.request_id`. `401` means a bad key, `402` a balance that is too low, `404` an unknown collection or subject, `409` a collection that already exists, and `503` an engine that can't serve the request right now. Failed requests are not charged.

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

| API | JavaScript | Python | Go | Ruby |
|---|---|---|---|---|
| Face recognition | [JavaScript](https://github.com/veristack-ai/face-recognition-api-javascript) | **this repo** | [Go](https://github.com/veristack-ai/face-recognition-api-go) | [Ruby](https://github.com/veristack-ai/face-recognition-api-ruby) |
| Face liveness | [JavaScript](https://github.com/veristack-ai/face-liveness-api-javascript) | [Python](https://github.com/veristack-ai/face-liveness-api-python) | [Go](https://github.com/veristack-ai/face-liveness-api-go) | [Ruby](https://github.com/veristack-ai/face-liveness-api-ruby) |
| ID document verification | [JavaScript](https://github.com/veristack-ai/id-document-verification-api-javascript) | [Python](https://github.com/veristack-ai/id-document-verification-api-python) | [Go](https://github.com/veristack-ai/id-document-verification-api-go) | [Ruby](https://github.com/veristack-ai/id-document-verification-api-ruby) |
| Document liveness | [JavaScript](https://github.com/veristack-ai/document-liveness-api-javascript) | [Python](https://github.com/veristack-ai/document-liveness-api-python) | [Go](https://github.com/veristack-ai/document-liveness-api-go) | [Ruby](https://github.com/veristack-ai/document-liveness-api-ruby) |
| Synthetic test documents | [JavaScript](https://github.com/veristack-ai/synthetic-test-documents-api-javascript) | [Python](https://github.com/veristack-ai/synthetic-test-documents-api-python) | [Go](https://github.com/veristack-ai/synthetic-test-documents-api-go) | [Ruby](https://github.com/veristack-ai/synthetic-test-documents-api-ruby) |

## About Veristack

[Veristack](https://veristack.id/?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=about) provides developer APIs for face recognition, face liveness,
ID document verification and synthetic test documents, all behind one API key.
Questions or integration help: [veristack.id](https://veristack.id/?utm_source=github&utm_medium=readme&utm_campaign=face-recognition-api-python&utm_content=contact).

Ready to build? [Get your free API key with GitHub](https://veristack.id/api/v1/auth/github?source=gh-face-py&next=/account) and run the examples above.
