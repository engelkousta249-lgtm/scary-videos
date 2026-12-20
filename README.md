# scary-videos

Makes one original horror short a day.

## Making a video
Commands here are capped at 10 minutes, so run `img.py` in the background and poll `img.log`. Nothing else heavy may run beside it (8 GB memory).

    bash tool/setup.sh                      # about 3 minutes
    mkdir -p /tmp/w && cd /tmp/w            # write story.json here
    T=<repo>/tool
    python3 $T/voice.py                     # prints the duration: aim for 38-58 s
    nohup python3 $T/img.py story.json > img.log 2>&1 &    # about 3 min a scene
    python3 $T/film.py test                 # writes sheet.jpg: look at it
    bash $T/render.sh                       # writes final.mp4, about 1 minute

To redraw a scene: delete its `pN.png`, change its `prompt` or `seed`, run `img.py` again. It skips scenes that already exist.

## story.json
See `stories/example-dont-count-the-stairs.json`. 8-10 scenes, each with:
- `lines`: narration, short sentences. `speed` (0.8 slow - 0.9), `pause` seconds after it.
- `prompt`: under 35 words, subject first, describing ONE clear picture. The comic style is added automatically. Repeat the same character description word for word in each scene. One person a scene. Say "nobody" in empty scenes.
- `seed`: any number.
- `motion`: zoom_in, zoom_out, punch (shock), shake (running), breathe, creep (slow dread), flicker.
- `focus`: optional [x, y] from 0 to 1, where the camera zooms, such as the face.
- `light`: 0.5 for dark. `lights_out`: true for a power cut. `flash`: true on the big shock.
- `sfx`: names, or [name, seconds from scene start]: boom, creak, thud, stab, power, rise, breath, run, steps, heartbeat, knock.

## Publishing
The finished file goes on the `latest` branch, which holds only the newest video so the repo stays small.

    cd <repo> && git checkout --orphan latest && git rm -rfq --cached . 
    cp /tmp/w/final.mp4 video.mp4 && git add -f video.mp4 && git commit -qm "Latest video" && git push -f origin latest
    git rev-parse HEAD                      # the commit for the public link
    git checkout -f main

Link: `https://raw.githubusercontent.com/engelkousta249-lgtm/scary-videos/<commit>/video.mp4`
Then add the video to `posted.json`, save its story in `stories/`, and push `main`.
