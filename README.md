# Photo Metadata Extractor — Online Deployment

This is the online deployment package for the Flask Photo Metadata Extractor.
It uses Docker so the hosting server has both Python/Flask and ExifTool installed.

## Important privacy note

When deployed online, selected images are uploaded to the hosting server for analysis.
The app writes each upload to a temporary file and attempts to delete it after analysis.
Do not upload private or sensitive images. Hosting providers may also keep server logs
and infrastructure backups outside this app's control.

## Deploy from an Android phone using GitHub + Render

1. Extract this ZIP on your phone.
2. Open GitHub in Chrome and sign in.
3. Create a new repository, for example `photo-metadata-extractor`.
4. Upload the *contents* of the `Photo_Metadata_Extractor_Online` folder to the repository root.
   Make sure `Dockerfile`, `app.py`, `requirements.txt`, `render.yaml`, and the `templates` folder
   are at the repository's top level (do not upload an extra enclosing folder layer).
5. Open Render and sign in with GitHub.
6. Choose **New** → **Web Service**, connect this repository, and choose the Docker runtime if asked.
   If Render detects `render.yaml`, it can also use the Blueprint flow.
7. Start deployment. When it succeeds, Render shows a public `https://...onrender.com` address.

## Local testing

Install ExifTool and Python dependencies, then run:

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:8000` locally. The online server uses Render's `PORT` environment variable.

## Notes

- Upload limit: 20 MB per image.
- The app uses ExifTool to read metadata and does not intentionally modify the uploaded image.
- GPS and camera metadata can reveal personal information.
- Free hosting availability, limits, and sleep behavior can change; check the hosting provider's current plan details.
