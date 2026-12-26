# NeedleDrop

A Sonos-replacement music app. It is a single-file web app (`web/index.html`) that talks to
Music Assistant (MA) over WebSocket, plus a thin Android WebView wrapper (`android/`).
Music Assistant runs as an add-on in Home Assistant (HA) on the ZBOX at 192.168.1.104.

## Layout

| Path | What it is |
|---|---|
| `web/index.html` | The whole app: HTML, CSS, JS in one file. Source of truth. |
| `android/src/com/needledrop/app/Main.java` | WebView wrapper. Loads the app URL with `?app=1` (forces phone layout). |
| `android/AndroidManifest.xml` | Package `com.needledrop.app`, targetSdk 34, versionCode 3 / 1.2. |
| `android/res/` | Launcher icon and styles. |
| `tests/` | Playwright tests (test2/4/5/6, speed). They expect a local stand-in MA server; it is not included. |

Not included on purpose: the signing keystore (`ks.jks`, password was "needledrop"; make a new one),
and `bin/` and `obj/` build outputs. Do not commit the keystore.

## Where it runs

- Deployed copy: `/homeassistant/www/lyra/index.html`, served at `http://192.168.1.104/local/lyra/index.html`.
- HA serves `/local` with a 31-day cache. The app has a `const BUILD='<timestamp>'` constant and
  checks for a newer build, so bump BUILD on every release.
- Phone layout: add `?app=1` to the URL.

## Deploy the web app

1. Put `web/index.html` into HA with the File editor add-on (`core_configurator`):
   save it to `/homeassistant/www/lyra/index.html`.
2. Open the URL above in a browser and hard-reload.

## Music Assistant connection

- WebSocket: `ws://192.168.1.104:8095/ws`. Send `{command, message_id, args}`. Authenticate with a
  long-lived token. Never put the token in source or in a link. The app takes it through the QR pairing (`#pair=`).
- Commands used include `players/all`, `player_queues/all`, `player_queues/play_media`,
  `music/search`, `music/<type>/library_items`, `music/recently_played_items`,
  `music/item_by_uri`, `metadata/get_image_palette`, `players/sleep_timer/*`.
- Sources enabled in MA: sonos_s1, radiobrowser, itunes_podcasts, radioparadise, internet_archive,
  somafm, nts, filesystem_local (`/media/Audiobooks`), plus user-added Pandora, ytmusic, jellyfin.
- Stream tuning: `volume_normalization_tracks = fallback_fixed_gain`, `volume_normalization_radio = fixed_gain`.

## Build the Android APK (no Gradle)

Uses the SDK build tools directly. Adjust paths to your SDK.

```bash
# 1. Compile resources
aapt package -f -M android/AndroidManifest.xml -S android/res -I $ANDROID_JAR -J gen
# 2. Compile Java (add the generated R.java from gen/)
javac -source 8 -target 8 -bootclasspath $ANDROID_JAR -d obj $(find android/src gen -name '*.java')
# 3. Dex
dx --dex --output=classes.dex obj        # or d8 --lib $ANDROID_JAR --output . $(find obj -name '*.class')
# 4. Package and align
aapt package -f -M android/AndroidManifest.xml -S android/res -I $ANDROID_JAR -F app.apk
aapt add app.apk classes.dex
zipalign -f 4 app.apk NeedleDrop-unsigned.apk
# 5. Sign with a keystore you create
apksigner sign --ks my.jks --out NeedleDrop.apk NeedleDrop-unsigned.apk
```

`ANDROID_JAR` is the `android.jar` from platform 23 or newer. Installs on Android 15 only because targetSdk is 34.

## Known issues

- Pandora in this MA version returns no song metadata. The app shows the station name instead.
- Samba (`\\192.168.1.104\media`) is not reachable from Windows File Explorer yet.
- Some artists show "No bio available" when MA has no description.
- On playlists, the "#" column header sits over the cover art.

## Related

- Vesta (smart-home app, separate repo `amon3411/lumen`) opens NeedleDrop from its speaker button.
  Version 1.40.0.
