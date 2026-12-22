"""Englische Ausgangstexte. Neue Texte nur HINTEN anhaengen - die Uebersetzungen verweisen per Nummer."""
KEYS = [
    "Settings",  # 0
    "Install",  # 1
    "Later",  # 2
    "Updating yt-dlp …",  # 3
    "Quit",  # 4
    "Ready",  # 5
    "Installing {names} …",  # 6
    "Downloading {names} … {value:.0f} %",  # 7
    "Cancel",  # 8
    "Couldn't download {names}. Check your internet connection and try again.",  # 9
    "yt-dlp updated: {before} → {after}",  # 10
    "yt-dlp is already the latest version ({after}).",  # 11
    "Snipload has been updated to version {v}.",  # 12
    "Play",  # 13
    "Couldn't get any frames from the video.",  # 14
    "No face found in this section.",  # 15
    "No face stays in one place – no facecam detected.",  # 16
    "in the center",  # 17
    "The camera fills the whole frame – there is no separate facecam.",  # 18
    "Facecam detected {pos} – visible in all {count} checked frames.",  # 19
    "at the top left",  # 20
    "at the top right",  # 21
    "at the top",  # 22
    "at the bottom left",  # 23
    "at the bottom right",  # 24
    "at the bottom",  # 25
    "on the left",  # 26
    "on the right",  # 27
    "Facecam detected {pos} – visible in {hits} of {count} frames, missing at {miss}.",  # 28
    "Facecam detected {pos}, but only visible in {hits} of {count} frames (missing e.g. at {miss}).",  # 29
    "Best quality",  # 30
    "Original",  # 31
    "Original + Facecam",  # 32
    "Facecam only",  # 33
    "Shorts 9:16",  # 34
    "Shorts + blur",  # 35
    "Facecam split",  # 36
    "Waiting…",  # 37
    "Cutting the section…",  # 38
    "Best",  # 39
    " + original",  # 40
    "Cancelled",  # 41
    "Starting…",  # 42
    "Done",  # 43
    "Error",  # 44
    "Unknown error.",  # 45
    "YouTube blocked the download – updating yt-dlp and trying again…",  # 46
    "Connecting to YouTube…",  # 47
    "Cutting out the facecam…",  # 48
    "Downloading…",  # 49
    "audio",  # 50
    "video",  # 51
    "Merging video and audio…",  # 52
    " · Shorts",  # 53
    " · Shorts+blur",  # 54
    " · Facecam split",  # 55
    "about {int} s left",  # 56
    "about {value} min left",  # 57
    "{value} files · ",  # 58
    "{files}in {secs:.0f} s",  # 59
    "Original + Facecam {size}",  # 60
    "Facecam 1:1 · {size}",  # 61
    "{names} missing. Install it under Settings → Tools.",  # 62
    "Converting to Shorts format didn't work.",  # 63
    "Downloading {what}…",  # 64
    "{float:.1f}× speed",  # 65
    "Downloading {what} and cutting…",  # 66
    "Reading video data…",  # 67
    "Unexpected error: {ex}",  # 68
    "Converting to {upper}…",  # 69
    "Video",  # 70
    "Download",  # 71
    "Show in folder",  # 72
    "Try again",  # 73
    "Close",  # 74
    "Looking for the facecam – one moment.",  # 75
    "Change",  # 76
    "There are no frames available for this video – please set the facecam by hand.",  # 77
    "Analyzing the frames and looking for the facecam …",  # 78
    "Getting frames from the section … {i}/{n}",  # 79
    "Facecam",  # 80
    "Width",  # 81
    "Height",  # 82
    "Facecam at the bottom",  # 83
    "Clear",  # 84
    "File no longer exists",  # 85
    "Language",  # 86
    "Restart now",  # 87
    "Check for updates",  # 88
    "Update",  # 89
    "Not installed",  # 90
    "This video is private.",  # 91
    "This video isn't available (deleted, blocked or not available in your country).",  # 92
    "This video is age-restricted and needs a sign-in.",  # 93
    "YouTube is currently blocking the request. Update yt-dlp in the settings and try again.",  # 94
    "YouTube refused the download (HTTP 403). Snipload already updated yt-dlp and tried again – wait a few minutes and try once more.",  # 95
    "Snipload can't open this link.",  # 96
    "No connection. Check your internet connection.",  # 97
    "Livestreams and premieres can only be downloaded after they've ended.",  # 98
    "yt-dlp is missing",  # 99
    "This is a playlist. Please paste the link of a single video.",  # 100
    "YouTube isn't responding. Check your internet connection.",  # 101
    "No video info found.",  # 102
    "This Snipload version doesn't know its build number – please download it once by hand from GitHub.",  # 103
    "The latest version doesn't contain a Snipload.exe.",  # 104
    "The update arrived incomplete. Please try again.",  # 105
    "The update arrived damaged (wrong checksum). Please try again.",  # 106
    "Self-update only works in the finished exe.",  # 107
    "No connection to GitHub.",  # 108
    "Downloading the update failed. Check your internet connection.",  # 109
    "The downloaded file isn't a valid exe.",  # 110
    "No releases found. (Is the GitHub repo private?)",  # 111
    "GitHub is rate-limiting requests right now. Try again later.",  # 112
    "GitHub answered with error {code}.",  # 113
    "Cancelled.",  # 114
    "end",  # 115
    "{h} h {m:02d} min",  # 116
    "{sec} s",  # 117
    "{m} min {s:02d} s",  # 118
    "{m} min",  # 119
    "Creating captions…",  # 120
    "Loading chat…",  # 121
    "Finding hype moments in the chat…",  # 122
    "Sent to Premiere Pro – it appears in the “Snipload” bin of your open project.",  # 123
    "Downloading the AI speech engine…",  # 124
    "Downloading the AI upscaler…",  # 125
    "Loading the audio of the section…",  # 126
    "Transcribing with AI…",  # 127
    "This program wasn't found on your PC.",  # 128
    "Premiere integration installed. Restart Premiere once – after that clips arrive automatically.",  # 129
    "Getting captions from YouTube…",  # 130
    "Loading Twitch chat…",  # 131
    "Loading emotes and badges…",  # 132
    "Loading the chat replay (whole stream, this can take a moment)…",  # 133
    "Importing into After Effects…",  # 134
    "Chat is only available for Twitch VODs and YouTube streams.",  # 135
    "Downloading the AI model ({mb} MB, only once)…",  # 136
    "{name} opened – the clip is in your clipboard: press Ctrl+V in the media panel.",  # 137
    "Rendering…",  # 138
    "Rendering chat…",  # 139
    "Creating GIF…",  # 140
    "AI upscaling ×{n}…",  # 141
    "Snipload needs Microsoft Edge WebView2 to show its window. It is part of Windows 11 and of most Windows 10 PCs, but it is missing here.\n\nClick OK to open Microsoft's download page. Install the \"Evergreen Bootstrapper\", then start Snipload again.",  # 142
    "Update available",  # 143
    "Exported “{name}”",  # 144
    "Show",  # 145
    "Export failed: {error}",  # 146
    "Update {v} is ready – restart to install",  # 147
    "Update {v} is available",  # 148
    "Quit while exporting?",  # 149
    "{n} exports are still running. They are cancelled if you quit now.",  # 150
    "An export is still running. It is cancelled if you quit now.",  # 151
    "Keep exporting",  # 152
    "Download now",  # 153
    "Everything is set up. You can start clipping.",  # 154
    "One-time setup",  # 155
    "Snipload needs {names} to download and cut videos. They are downloaded once (about 110 MB) and kept up to date automatically.",  # 156
    "A new version is available.",  # 157
    "Downloading the update… {p} %",  # 158
    "Restart and update",  # 159
    "Download update",  # 160
    "Open the download page",  # 161
    "Keyboard shortcuts",  # 162
    "Drop the link to open it",  # 163
    "Lost the connection to Snipload. Please restart the app.",  # 164
    "Click to type a value",  # 165
    "No video open",  # 166
    "Find a video or paste a link, then cut your clip here.",  # 167
    "Find a video",  # 168
    "Opening the video…",  # 169
    "Couldn’t open this video",  # 170
    "Back",  # 171
    "This stream is still live. Open its recording (VOD) to clip it, or wait until the stream has ended.",  # 172
    "This video has no length information, so it can’t be cut.",  # 173
    "Preview without sound: this video can only be shown as still frames here. The export has sound.",  # 174
    "Open the original page",  # 175
    "Close this video",  # 176
    "Play or pause",  # 177
    "Start of the clip",  # 178
    "End of the clip",  # 179
    "Repeat the clip while playing",  # 180
    "Mute",  # 181
    "Jump to the start of the clip",  # 182
    "Jump to the end of the clip",  # 183
    "Start the clip here",  # 184
    "End the clip here",  # 185
    "Save this frame as an image",  # 186
    "Zoom out",  # 187
    "Zoom in",  # 188
    "Zoom to the clip",  # 189
    "Show the whole video",  # 190
    "Find the facecam first, or draw its frame in the picture.",  # 191
    "This clip is already in the list.",  # 192
    "Added clip {n}. Pick the next part, then export them all at once.",  # 193
    "One of the most replayed moments",  # 194
    "The chat went wild here ({n} messages)",  # 195
    "Drag the white frame to pick your clip. Scroll to zoom.",  # 196
    "Frame saved as an image",  # 197
    "Load the chat first.",  # 198
    "Exporting {n} clips",  # 199
    "Export started",  # 200
    "Search or paste a link",  # 201
    "What do you want to clip?",  # 202
    "Paste a link or type a Twitch channel",  # 203
    "Paste a link or search YouTube",  # 204
    "Live",  # 205
    "Upcoming",  # 206
    "Open in the editor",  # 207
    "Open the full stream at this moment",  # 208
    "Go to the channel",  # 209
    "Copy link",  # 210
    "Link copied",  # 211
    "Remove from this list",  # 212
    "Untitled",  # 213
    "{n} views",  # 214
    "Works with YouTube videos, streams and Shorts, and with Twitch VODs and clips. Copy a link and press Ctrl+V anywhere in Snipload to open it.",  # 215
    "Saved channels",  # 216
    "Remove from saved channels",  # 217
    "Recently opened",  # 218
    "The search didn’t work",  # 219
    "Nothing found for “{q}”",  # 220
    "Twitch search finds channels. Type the name of a streamer, or paste a link to a VOD or clip.",  # 221
    "Check the spelling, or paste the link of the video instead.",  # 222
    "Couldn’t open this channel",  # 223
    "Removed from saved channels",  # 224
    "Saved. You’ll find the channel on the start page.",  # 225
    "Saved",  # 226
    "Save channel",  # 227
    "Open on {site}",  # 228
    "This stream has no recording yet. The streamer may have turned VODs off.",  # 229
    "{n} watching",  # 230
    "Clip the running stream",  # 231
    "Nothing here yet",  # 232
    "This channel has no {what}.",  # 233
    "Export",  # 234
    "You are exporting sound only, so the picture format doesn’t matter. Change this on the Export tab.",  # 235
    "Crop",  # 236
    "Position",  # 237
    "You can also drag the frame in the picture, or the result itself.",  # 238
    "The whole picture stays visible. The space above and below is filled with a blurred copy of the video.",  # 239
    "Find it again",  # 240
    "Find the facecam",  # 241
    "Draw it myself",  # 242
    "Snipload looks at ten frames of your clip and finds the camera on its own. You can adjust the frame afterwards.",  # 243
    "Layout",  # 244
    "Facecam height",  # 245
    "Gameplay zoom",  # 246
    "Facecam zoom",  # 247
    "Remember this layout",  # 248
    "Use the same sizes for your next videos",  # 249
    "Tip: drag inside the result to move the picture, scroll to zoom, and drag the border between the two parts.",  # 250
    "Also keep the uncropped clip",  # 251
    "No speech found in this part of the video.",  # 252
    "Captions are for video exports. You are exporting sound only.",  # 253
    "You can keep working while the captions are created.",  # 254
    "AI transcription (works with every video)",  # 255
    "YouTube subtitles: {name}",  # 256
    "(automatic)",  # 257
    "From",  # 258
    "Accuracy",  # 259
    "Fast",  # 260
    "Balanced",  # 261
    "Spoken language",  # 262
    "Detect automatically",  # 263
    "Translate to English",  # 264
    "The speech model ({mb} MB) is downloaded once. Everything runs on your PC, nothing is uploaded.",  # 265
    "Create captions for this clip",  # 266
    "Animated captions like in Premiere or CapCut: word by word, in your font and colors.",  # 267
    "Your clip now reaches beyond the captions.",  # 268
    "Create them again",  # 269
    "Show captions",  # 270
    "Style",  # 271
    "Text",  # 272
    "Font",  # 273
    "Size",  # 274
    "From the top of the picture. You can also drag the captions in the preview.",  # 275
    "Words at once",  # 276
    "Lines",  # 277
    "All caps",  # 278
    "Letter spacing",  # 279
    "Colors",  # 280
    "Spoken word",  # 281
    "Box",  # 282
    "Outline",  # 283
    "Shadow",  # 284
    "Color",  # 285
    "Glow",  # 286
    "Grow",  # 287
    "Off",  # 288
    "Box behind the text",  # 289
    "Box opacity",  # 290
    "Motion",  # 291
    "New words appear with",  # 292
    "Pop",  # 293
    "Fade",  # 294
    "Slide",  # 295
    "Cut",  # 296
    "Spoken word bounces",  # 297
    "Dim the words not yet spoken",  # 298
    "Words",  # 299
    "Click a line to fix a word. Click the time to jump there.",  # 300
    "Save as",  # 301
    "Part of the video",  # 302
    "Separate .srt file",  # 303
    "For Premiere, CapCut or YouTube",  # 304
    "Check the exact look",  # 305
    "Start over",  # 306
    "Captions are hidden.",  # 307
    "Couldn’t render the preview.",  # 308
    "Exactly as it will be exported",  # 309
    "Search fonts",  # 310
    "Made for captions",  # 311
    "Your font files",  # 312
    "Installed on this PC",  # 313
    "No font with this name.",  # 314
    "Add a font file",  # 315
    "Added “{name}”",  # 316
    "Chat is for video exports. You are exporting sound only.",  # 317
    "This video has no chat replay. Chat works with Twitch VODs and with YouTube streams that have a chat replay.",  # 318
    "Nobody wrote in the chat during this part.",  # 319
    "Get the chat of your clip. Show it in the video, or save it as its own transparent video for Premiere, After Effects or CapCut.",  # 320
    "Load the chat of this clip",  # 321
    "Your clip now reaches beyond the loaded chat.",  # 322
    "{n} messages loaded",  # 323
    "Load again",  # 324
    "In the video",  # 325
    "Show the chat in the video",  # 326
    "Corner",  # 327
    "Top left",  # 328
    "Top right",  # 329
    "Bottom left",  # 330
    "Bottom right",  # 331
    "As its own file",  # 332
    "Don’t save the chat separately",  # 333
    "Transparent MOV (Premiere, After Effects, DaVinci)",  # 334
    "Transparent WebM (CapCut, browsers)",  # 335
    "Green screen MP4 (works everywhere)",  # 336
    "The chat is saved next to your clip, with the same length. Put it on a track above the video.",  # 337
    "Look",  # 338
    "Text size",  # 339
    "Bubble behind each message",  # 340
    "Dark panel behind the chat",  # 341
    "Darkness",  # 342
    "Badges",  # 343
    "Emotes",  # 344
    "Colored names",  # 345
    "Messages stay for",  # 346
    "Always",  # 347
    "Best moments",  # 348
    "The busiest moments are marked on the timeline. Click one of the chips above the timeline to jump there.",  # 349
    "Snipload reads the whole chat and marks where it was busiest. That is usually where the best clips are.",  # 350
    "Search again",  # 351
    "Find the best moments",  # 352
    "Speed",  # 353
    "Picture",  # 354
    "Brightness",  # 355
    "Contrast",  # 356
    "Sharpen",  # 357
    "AI (Real-ESRGAN)",  # 358
    "Method",  # 359
    "The AI upscaler is downloaded once (about 45 MB).",  # 360
    "The AI redraws every frame. That looks much sharper, but takes a few minutes per minute of video.",  # 361
    "Uses the Topaz Video AI installed on this PC. You need to be signed in to Topaz.",  # 362
    "Scales the picture up and sharpens it. Quick, and fine for most clips.",  # 363
    "Topaz Video AI appears here as soon as it is installed.",  # 364
    "Upscale",  # 365
    "Frames per second",  # 366
    "As in the video",  # 367
    "Sound",  # 368
    "Volume",  # 369
    "Even out the loudness",  # 370
    "The usual level for Shorts, Reels and TikTok",  # 371
    "Remove the sound",  # 372
    "Fade in",  # 373
    "Fade out",  # 374
    "Sound only",  # 375
    "Quality",  # 376
    "Best available",  # 377
    "Cut exactly to the frame",  # 378
    "Off is faster, but the clip can start a moment early",  # 379
    "Keep the file under",  # 380
    "No limit",  # 381
    "Smaller file (H.265)",  # 382
    "Half the size, but some apps can’t open it",  # 383
    "Format",  # 384
    "GIFs get big quickly. Keep them short, a few seconds work best.",  # 385
    "File name",  # 386
    "File",  # 387
    "Name",  # 388
    "Remove",  # 389
    "Several clips at once",  # 390
    "Pick a part, add it to the list, pick the next one. All clips are exported with the same settings.",  # 391
    "Add the current clip",  # 392
    "Don’t open",  # 393
    "Project bin",  # 394
    "At the playhead",  # 395
    "New sequence",  # 396
    "The clip appears in your open Premiere project by itself.",  # 397
    "The first time, Premiere needs one restart. After that every clip appears in your open project by itself.",  # 398
    "The clip is imported into After Effects and opened as a composition.",  # 399
    "{name} opens and the clip is in your clipboard: press Ctrl+V in its media panel.",  # 400
    "No editing program found on this PC. You can add one in the settings.",  # 401
    "Then open in",  # 402
    "best quality",  # 403
    "Captions",  # 404
    "Chat",  # 405
    "upscaled to {p}",  # 406
    "under {n} MB",  # 407
    "{n} clips",  # 408
    "Export {n} clips to {name}",  # 409
    "Export to {name}",  # 410
    "Export {n} clips",  # 411
    "Via clipboard",  # 412
    "No editing program found",  # 413
    "Open in",  # 414
    "Add a program…",  # 415
    "Copied. Press Ctrl+V in your editing program or in a chat.",  # 416
    "Copying files only works on Windows.",  # 417
    "Exports",  # 418
    "Saved in",  # 419
    "Clear finished",  # 420
    "Nothing exported yet",  # 421
    "Cut a clip in the editor and press Export. You can follow the progress here.",  # 422
    "Waiting for its turn",  # 423
    "Working…",  # 424
    "{n} files",  # 425
    "Sent to {name}",  # 426
    "AI upscaling didn’t work, the fast method was used instead.",  # 427
    "Something went wrong.",  # 428
    "Copy the file",  # 429
    "Search your clips",  # 430
    "Library",  # 431
    "More",  # 432
    "Clear the list (keeps your files)",  # 433
    "Clear the library?",  # 434
    "The list is emptied. Your video files stay where they are.",  # 435
    "Your clips will collect here",  # 436
    "Everything you export shows up in the library, ready to play, send to your editing program or clip again.",  # 437
    "No clip matches “{q}”",  # 438
    "Clip this video again",  # 439
    "Remove from the library",  # 440
    "Delete the files",  # 441
    "Delete the file",  # 442
    "Delete this clip?",  # 443
    "“{name}” is deleted from your PC. This can’t be undone.",  # 444
    "Delete",  # 445
    "File is gone",  # 446
    "Example: {name}.mp4",  # 447
    "General",  # 448
    "Restart Snipload?",  # 449
    "The new language is used after a restart.",  # 450
    "Save clips in",  # 451
    "Open the folder",  # 452
    "File names",  # 453
    "You can use {title}, {channel}, {start}, {end}, {date} and {id}.",  # 454
    "Play a sound when exports are done",  # 455
    "Use the graphics card for exports",  # 456
    "Much faster. Turn it off if exports fail or look wrong.",  # 457
    "Sign in with your browser",  # 458
    "For age-restricted and members-only videos. Snipload uses the sign-in of this browser.",  # 459
    "Direct import",  # 460
    "Editing programs",  # 461
    "Snipload looks for Premiere Pro, After Effects, DaVinci Resolve, VEGAS and CapCut. None of them was found. You can add any other program yourself.",  # 462
    "Connection to Premiere Pro",  # 463
    "Installed",  # 464
    "Install again",  # 465
    "Installed. Restart Premiere once, after that clips arrive in your project by themselves.",  # 466
    "A small extension that puts every exported clip into your open project.",  # 467
    "Clips arrive in Premiere",  # 468
    "AI captions",  # 469
    "Speech recognition runs on your PC. A model is downloaded the first time you use it.",  # 470
    "Upscaling",  # 471
    "AI upscaling that runs on any graphics card",  # 472
    "Found",  # 473
    "Not found",  # 474
    "Used automatically when it is installed on this PC",  # 475
    "Download engine",  # 476
    "Missing",  # 477
    "{n} days old. YouTube changes often, an update is a good idea.",  # 478
    "Up to date. Snipload updates it by itself.",  # 479
    "Reads and downloads the videos",  # 480
    "Cuts and converts the clips",  # 481
    "Checking…",  # 482
    "Version {v} is available",  # 483
    "Downloading version {v}…",  # 484
    "Version {v} is ready. It is installed when you close Snipload.",  # 485
    "You have the newest version.",  # 486
    "About",  # 487
    "Update automatically",  # 488
    "Licenses",  # 489
    "Chapters",  # 490
    "Most replayed and chat activity",  # 491
    "Find",  # 492
    "Editor",  # 493
    "Videos",  # 494
    "Streams",  # 495
    "Shorts",  # 496
    "Past broadcasts",  # 497
    "Highlights",  # 498
    "Uploads",  # 499
    "Top clips this week",  # 500
    "Top clips this month",  # 501
    "Top clips of all time",  # 502
    "Enhance",  # 503
    "Vertical",  # 504
    "Vertical, full picture",  # 505
    "Gameplay and facecam",  # 506
    "Vertical 9:16",  # 507
    "Vertical 9:16 with blur",  # 508
    "Gameplay and facecam 9:16",  # 509
    "Channels",  # 510
    "Everywhere",  # 511
    "Jump to the start or end of the clip",  # 512
    "Step 1 second (Shift: 5 seconds, Alt: one frame)",  # 513
    "Jump 10 seconds back or forward",  # 514
    "Add the clip to the list",  # 515
    "Zoom the timeline",  # 516
    "Open the link from the clipboard",  # 517
    "Switch between Find, Editor, Exports and Library",  # 518
    "Show these shortcuts",  # 519
    "The preview of this video has no sound. The export has sound.",  # 520
    "Snipload is free to use. Copying it, uploading it somewhere else or passing it off as your own is not allowed.",  # 521
    "Auto-Clips",  # 522
    "Snipload watches a folder for clip orders – for example from Claude – and cuts them by itself: facecam on top, the content below, with captions if the order asks for them. Finished clips are saved in the same folder.",  # 523
    "Watch the folder",  # 524
    "Folder",  # 525
    "Not chosen yet",  # 526
    "Auto-Clip · 9:16",  # 527
    " · {n} parts",  # 528
    "Downloading part {i} of {n}…",  # 529
    "Finding the facecam and the meme…",  # 530
    "Upscaling the facecam with Topaz…",  # 531
    "Upscaling the meme with Topaz…",  # 532
    "Rendering the Short…",  # 533
    "Rendering the Short didn't work.",  # 534
    "no facecam found",  # 535
    "Auto-Clips: the order {name} can't be read: {error}",  # 536
    "Auto-Clips: new order “{title}”",  # 537
    "The order file is gone – put it into the Auto-Clips folder again.",  # 538
    "The folder doesn't exist.",  # 539
    "Checking where the meme starts and ends…",  # 540
    "part {i}",  # 541
    "no captions in part {parts}: the meme already has its own",  # 542
    "no captions: the meme already has its own",  # 543
    "Auto-Clips: Premiere Pro wasn't found on this PC.",  # 544
    "Auto-Clips: “{title}” is going to Premiere as a new sequence.",  # 545
    "Auto-Clips: “{title}” is waiting for Premiere – it arrives as soon as you open a project.",  # 546
    "The suggestions couldn’t be loaded",  # 547
    "Suggestions",  # 548
    "Popular clips from other channels that you haven’t uploaded yet. Watch them, then download the moment from the stream with one click.",  # 549
    "Refresh",  # 550
    "All",  # 551
    "No suggestions yet",  # 552
    "Claude puts the most popular clips of the channels you follow here. They show up as soon as there are some.",  # 553
    "Nothing downloaded or hidden yet",  # 554
    "You’ve gone through all of them",  # 555
    "New suggestions show up here when Claude finds more.",  # 556
    "Updated {when}",  # 557
    "{n} parts",  # 558
    "Check the moment",  # 559
    "Downloaded",  # 560
    "Hidden",  # 561
    "Watch",  # 562
    "Show again",  # 563
    "Hide",  # 564
    "Stream from {date}",  # 565
    "Stream",  # 566
    "at {time}",  # 567
    "Downloading {n} parts of “{title}”",  # 568
    "Downloading “{title}”",  # 569
    "Part {i}",  # 570
    "Original Short",  # 571
    "This suggestion is gone.",  # 572
    "Snipload looks for the list here: {folder}",  # 573
    "Short audio",  # 574
    "Download the Short’s audio",  # 575
    "Downloading the audio of “{title}”",  # 576
    "Clips are saved to {folder}",  # 577
    'Facecams',  # 578
    'Drop in a meme – Snipload picks the matching reaction from your facecam collection and lines it up with the right moment.',  # 579
    'Choose a meme',  # 580
    'No facecam collection found yet.',  # 581
    'Snipload looks for a folder “Facecams” with a file “_index.json” here:',  # 582
    'Choose folder',  # 583
    'Drop a meme here',  # 584
    'Snipload listens for loud bangs and the highlight, looks at the picture and reads the file name – then it suggests the best reactions from your collection.',  # 585
    'Looking at the meme …',  # 586
    'No matching facecam found – is your collection empty?',  # 587
    'Play / pause (space)',  # 588
    'Facecam sound',  # 589
    'Meme sound',  # 590
    'What Snipload noticed',  # 591
    'Nothing special – a calm reaction fits best.',  # 592
    'Loud bang at {time}',  # 593
    'Facecam from {time}',  # 594
    'Best match',  # 595
    'Starts at {time}',  # 596
    'Runs from the start',  # 597
    'Best matches',  # 598
    'Put the facecam in at {time} of the meme',  # 599
    'start it at {sec} s',  # 600
    'Start the facecam at {sec} s, at the same time as the meme',  # 601
    'Let the facecam run from the start of the meme',  # 602
    'He says: “{text}”',  # 603
    'Send to Premiere',  # 604
    'Copy file',  # 605
    'Then paste it with Ctrl+V in your editor',  # 606
    'Copied – paste it with Ctrl+V in your editor.',  # 607
    'Your collection',  # 608
    '{n} reactions',  # 609
    'Drop a meme to find the matching facecam',  # 610
    'Couldn’t open the dropped file – use “Choose a meme” on the Facecams page.',  # 611
    'Scare',  # 612
    'For jumpscares and horror memes',  # 613
    'Scream',  # 614
    'For loud hype moments',  # 615
    'Shock',  # 616
    'For “WHAT?!” moments',  # 617
    'Disbelief',  # 618
    'For “I can’t believe it”',  # 619
    'Amazed',  # 620
    'For crazy builds, tricks and skills',  # 621
    'Laughing',  # 622
    'For funny memes',  # 623
    'Grinning',  # 624
    'For slightly funny or cheeky ones',  # 625
    'Cringe',  # 626
    'For weird or awkward memes',  # 627
    'Confused',  # 628
    'For “huh?” moments',  # 629
    'Nervous',  # 630
    'For tension right before something happens',  # 631
    'Sad',  # 632
    'For sad or emotional clips',  # 633
    'Aww',  # 634
    'For cute and wholesome clips',  # 635
    'Tired',  # 636
    'For boring memes',  # 637
    'Thinking',  # 638
    'For puzzles, tricks, “how does that work?”',  # 639
    'Watching',  # 640
    'As a calm face while watching',  # 641
    'Chilling',  # 642
    'For relaxed, smug moments',  # 643
    'Loud bang at {time} after a quiet part – like a jumpscare',  # 644
    'The picture flashes at {time}',  # 645
    'It builds up before the bang – a nervous face fits before it',  # 646
    'Dark picture',  # 647
    'Steady music – more something to marvel at',  # 648
    'Lots of fast cuts – more on the funny side',  # 649
    'Calm and slow – more sad or sweet',  # 650
    'The meme has no sound',  # 651
    'No bang – the loudest moment is at {time}',  # 652
    'The file name says “{word}”',  # 653
    'Sound: mostly the voice',  # 654
    'Sound: some background',  # 655
    'Sound: lots of background',  # 656
    'No sound',  # 657
    'ffmpeg is missing – install it in the settings first.',  # 658
    'Listening to the meme …',  # 659
    'Looking at the picture …',  # 660
    "Couldn't read this video.",  # 661
    'Choosing facecams …',  # 662
    "That's not a video file.",  # 663
    'Getting to know your shorts … {n}/{total}',  # 664
    'Comparing with your shorts …',  # 665
    "Couldn't cut the facecam out of your short.",  # 666
    'From your short',  # 667
    'The facecam from your short',  # 668
    'You already used this meme in “{name}” – same facecam, same timing.',  # 669
    'From “{name}”',  # 670
    'The sound comes from your short (meme + his reaction), so the meme sound is muted here.',  # 671
    'Before it: “{name}”',  # 672
    'Before it, from the start until {time}: “{name}” (he just watches)',  # 673
    'Send both to Premiere',  # 674
    'Copy both files',  # 675
    'Memes',  # 676
    'Ready-made memes for your shorts. Watch them, download one with a click and find the matching facecam right away.',  # 677
    'Most popular',  # 678
    'Newest',  # 679
    'Used',  # 680
    'Jumpscare at {time}',  # 681
    'Audio only (MP3)',  # 682
    'Just the scream (MP3)',  # 683
    'Open in the browser',  # 684
    'Mark as used',  # 685
    'Mark as not used',  # 686
    'Downloading …',  # 687
    'Downloading the scream of “{title}”',  # 688
    'Memes are saved to {folder}',  # 689
    'The memes couldn’t be loaded',  # 690
    'No memes yet',  # 691
    'This meme is gone.',  # 692
    'scream',  # 693
    'Make the video',  # 694
    'Facecam on top, the meme below, his scream from the original clip – without text',  # 695
    'Remove from the selection',  # 696
    'Add to one video with several memes',  # 697
    'Download the video',  # 698
    '{n} selected',  # 699
    'One video, about {time}',  # 700
    'Pick more memes for one video with several jumpscares',  # 701
    'Make one video',  # 702
    'Cutting the video …',  # 703
    'Alternating',  # 704
    'Reaction: {name}',  # 705
    'Which facecam reaction the finished video uses',  # 706
    'Alternate automatically',  # 707
    'a different one each time',  # 708
    'Always this one',  # 709
    '{time} lead-in',  # 710
    'No jumpscare reaction yet',  # 711
    'For the finished video Snipload needs facecam clips where he gets scared – in your facecam collection, folder “Schreck”.',  # 712
    'Open the facecams',  # 713
    'Starting …',  # 714
    'Your video is ready',  # 715
    'no text – add title and watermark yourself',  # 716
    'Then paste it into your editing program with Ctrl+V',  # 717
    'File copied – paste it with Ctrl+V.',  # 718
    'Couldn’t copy the file.',  # 719
    'Open in After Effects',  # 720
    'Pick at least one meme.',  # 721
    "Your facecam collection wasn't found.",  # 722
    'Your facecam collection has no jumpscare reaction yet.',  # 723
    'Downloading {name} …',  # 724
    "Couldn't download {name}.",  # 725
    'Finding the jumpscare …',  # 726
    'No jumpscare found in {name}.',  # 727
    'Finished videos',  # 728
    "Couldn't cut the video.",  # 729
    'Snipload builds this video itself – click “Make the video”.',  # 730
    'The clown parts are missing on this PC (settings folder, “clown”).',  # 731
    'Downloading the scene …',  # 732
    'Building in the clown …',  # 733
    "Couldn't build in the clown.",  # 734
    'Build the clown video',  # 735
    'Own clown',  # 736
    'Not built yet – Snipload puts the clown in when you make the video.',  # 737
    'Original scene in the browser',  # 738
    'The scene comes from another jumpscare video – Snipload puts the clown in itself.',  # 739
    'The clown video is ready',  # 740
    'Sending to After Effects …',  # 741
    'After Effects is rendering …',  # 742
    'Waiting for After Effects …',  # 743
    "Couldn't send it to After Effects.",  # 744
    'After Effects: {error}',  # 745
    "After Effects didn't take the job – is it open, with your project?",  # 746
    'After Effects took too long.',  # 747
    'Enter a title first.',  # 748
    'Title',  # 749
    'Finish in After Effects',  # 750
    'Puts the video into your After Effects template, sets this title and renders.',  # 751
    'Done in After Effects: {name}',  # 752
    'Your short is ready',  # 753
    'Only import',  # 754
    "After Effects wasn't found on this PC.",  # 755
    'Other title',  # 756
    'Opened in After Effects: {name}',  # 757
    'Opening in After Effects …',  # 758
    'Puts the video into your template, sets the title and renders it.',  # 759
    'Puts the video into your template with this title and opens it – you render yourself.',  # 760
    'Both use your After Effects template with title and watermark – “Finish” renders it right away.',  # 761
    'Other title? Change it and render again.',  # 762
    'Render again',  # 763
    'Straight into After Effects',  # 764
    'If After Effects is open, every finished video goes straight into your template, gets a title and is rendered into your Videos folder.',  # 765
    "After Effects didn't take the job. Start the bridge there once: File > Scripts > Run Script File > Documents\\Claude-AE\\claude_bridge.jsx",  # 766
    'Waiting …',  # 767
    'Working …',  # 768
    'On: each finished cut goes into your After Effects template with its title and is rendered into your Videos folder. Off: it only opens there, so you can add subtitles first.',  # 769
    'After Effects wasn’t found – the finished cuts land in “Auto Clips”.',  # 770
    'After Effects is open – every cut gets its title there.',  # 771
    'Open After Effects with your project (and the bridge) – otherwise the cuts wait in “Auto Clips”.',  # 772
    'Make all ({n})',  # 773
    'Make all',  # 774
    'Makes every clip in this list into a finished Short, one after another in the background – your facecam on top, the meme below, cut like the original, upscaled and titled in After Effects.',  # 775
    'Topaz',  # 776
    'Facecam upscaled with Topaz (Iris 3, x2) on half the graphics card – the PC stays usable. About 10 minutes per clip.',  # 777
    'Topaz Turbo',  # 778
    'Topaz on the whole graphics card – about twice as fast, but the PC gets slow. Good for overnight.',  # 779
    'Without Topaz: ready in 1–2 minutes, the facecam looks softer.',  # 780
    'Stopped',  # 781
    'Didn’t work: {error}',  # 782
    'Make it again',  # 783
    'Make it',  # 784
    'Facecam on top, meme below, cut like the original Short, upscaled – then your After Effects template with this title.',  # 785
    'Title in After Effects',  # 786
    'Already on your channel: {title}',  # 787
    'Stop',  # 788
    'Finished',  # 789
    'Opened in After Effects',  # 790
    'Cut is ready',  # 791
    'Send to After Effects',  # 792
    'Making {n} videos – one after another in the background.',  # 793
    'Making “{title}” …',  # 794
    'Already running.',  # 795
    'Pick at least one suggestion.',  # 796
    'Finding the original Short in the stream…',  # 797
    'Downloading the sound of the original Short…',  # 798
    'sound from the original Short (the stream was muted)',  # 799
    'After Effects …',  # 800
    "After Effects wasn't open – the cut is ready, send it to After Effects later.",  # 801
    'Finished: “{title}” is in your videos folder.',  # 802
    '“{title}” is cut – After Effects: {error}',  # 803
    'Highlight at {time}',  # 804
    'Your facecam collection has no reactions with a lead-in yet (folder Fake-Reactions).',  # 805
    'Donut watches quietly and reacts right at the highlight.',  # 806
    "Normal clips and jumpscares can't go into one video.",  # 807
    'Choosing the reaction …',  # 808
    'After Effects: no title, only your watermark',  # 809
    'Only watermark',  # 810
    'Without title (only watermark)',  # 811
    'the meme has its own text',  # 812
    'Decide automatically',  # 813
    'no title when the meme has its own text at the top',  # 814
    'Without title',  # 815
    'No title in After Effects – only your watermark (for memes that have their own text at the top).',  # 816
    'Only your watermark',  # 817
    'No title – the meme has its own text at the top, so only your watermark goes on.',  # 818
    'No title – only your watermark goes on.',  # 819
    'Shortening the clip …',  # 820
    'Sad – he only watches',  # 821
    'Donut watches sadly the whole time – the clip runs to the end.',  # 822
    'Snipload {v} is ready – it installs itself when you close Snipload.',  # 823
    'This story is gone.',  # 824
    'Pick a voice for every role first.',  # 825
    "ElevenLabs doesn't accept the key. Copy it again from elevenlabs.io and save it.",  # 826
    'Your ElevenLabs credits are used up for this month.',  # 827
    "ElevenLabs can't be reached. Check your internet connection.",  # 828
    'ffmpeg is missing.',  # 829
    'Voice ready',  # 830
    'ElevenLabs is speaking … {n}/{total}',  # 831
    'ElevenLabs is speaking …',  # 832
    'Connect ElevenLabs first.',  # 833
    'Narrator',  # 834
    'Dad',  # 835
    'Mom',  # 836
    'Little sister',  # 837
    'Little brother',  # 838
    'Best friend',  # 839
    'Teacher',  # 840
    'Grandma',  # 841
    'Someone else',  # 842
    'Roblox Stories',  # 843
    'Your own stories in the style of the big story shorts – voices from ElevenLabs, scenes filmed in Roblox, captions word by word.',  # 844
    'The stories couldn’t be loaded',  # 845
    'Paste your ElevenLabs API key',  # 846
    'Connect',  # 847
    'ElevenLabs is connected.',  # 848
    'Voices from ElevenLabs',  # 849
    'Snipload uses your ElevenLabs account for the narrator and every character. The key stays on this PC.',  # 850
    'Where do I find my key?',  # 851
    'Loading your voices …',  # 852
    'Listen to this voice',  # 853
    'Each role keeps its voice in every story. Voices you add to your ElevenLabs account show up here too.',  # 854
    'Reload voices',  # 855
    'Disconnect',  # 856
    'The preview couldn’t be played.',  # 857
    '{n} words',  # 858
    'Voice ready · {s}',  # 859
    'About {s}',  # 860
    'Roblox scenes {n}/{total}',  # 861
    'Video ready',  # 862
    'Make the voice again',  # 863
    'Make the voice',  # 864
    'Listen',  # 865
    'Hide the script',  # 866
    'Show the script',  # 867
    'Show the video',  # 868
    'The voice is ready ({s}).',  # 869
    'Stories',  # 870
    'Saved in {folder}',  # 871
    'No stories yet',  # 872
    'Make the voice first.',  # 873
    'Roblox scenes missing: {list}',  # 874
    'Putting the story together …',  # 875
    'Rendering the video …',  # 876
    'Make the video',  # 877
    'Make the video again',  # 878
    'The video is ready.',  # 879
    'These voices only work through the API with a paid ElevenLabs plan (Starter is enough).',  # 880
    'Try it',  # 881
    "Hear this role's first line in this voice",  # 882
    'Voices with ∞ come from ElevenLabs itself and stay available for good.',  # 883
    'Changing the speed costs no credits.',  # 884
    'Main character',  # 885
    "Tells the story and speaks the kid's own lines. Best with your own voice.",  # 886
    "The kid's dad",  # 887
    "The kid's mom",  # 888
    'A little girl, about 7',  # 889
    'A little boy, about 7',  # 890
    "The kid's best friend",  # 891
    'A teacher at school',  # 892
    "The kid's grandma",  # 893
    'Anyone else in the story',  # 894
    'your voice',  # 895
    'Want your own voice for the main character? Clone it at ElevenLabs (Voices → + → Instant Voice Clone), then press “{button}”.',  # 896
    'How do I clone my voice?',  # 897
    'Your own voice now speaks the main character.',  # 898
    'Your ElevenLabs key is missing a permission ({perm}). In ElevenLabs, allow “Text to Speech” and “Voices: Write” for the key, or create a new key.',  # 899
    'The main character is you in every story. Everyone else gets a fitting voice for each story – you can change it in the story.',  # 900
    'Show the voices',  # 901
    'Hide the voices',  # 902
    'Music',  # 903
    'On',  # 904
    'Make music and sounds',  # 905
    'Make music and sounds again',  # 906
    'Music and sounds ready',  # 907
    'ElevenLabs is composing …',  # 908
    'Music and sounds are ready. Make the video again to hear them.',  # 909
    'ElevenLabs makes music and sound effects to fit each story (costs credits). Your own music.mp3 in the story folder works too.',  # 910
    "Your ElevenLabs plan or key can't make music. Allow “Music Generation” for the key, or put your own music.mp3 into the story folder.",  # 911
    'ElevenLabs is making the sounds …',  # 912
    'Watermark',  # 913
    'Your name, small and see-through in the video. Leave empty for none.',  # 914
    "Your ElevenLabs key isn't allowed to do this yet ({perm}). In ElevenLabs open API Keys, edit your key and allow “Music Generation” and “Sound Effects” – or create a new key without restrictions.",  # 915
    'The meme starts {n} s later – no facecam can watch that long without looping.',  # 916
    'Next videos',  # 917
    'Finished ({n})',  # 918
    'Less',  # 919
    'Voices and settings',  # 920
    'Cut it again',  # 921
    'Let Claude film it again',  # 922
    'Claude is working on the video',  # 923
    'Claude is open. Press Send there and it gets to work.',  # 924
    'Open Claude again',  # 925
    'Remove the order',  # 926
    'No news for a while. Check the chat in Claude.',  # 927
    'Claude is open with everything filled in. Just press Send.',  # 928
    'Claude is open in the browser. Send the order in the Claude app on this PC, otherwise it can’t reach Roblox Studio.',  # 929
    '“{title}” is finished.',  # 930
    'No new stories right now',  # 931
    'Ask Claude for new ideas.',  # 932
    'Snipload {v} is here',  # 933
    'Snipload restarts by itself in {n} s and is back right away.',  # 934
    'Installing …',  # 935
    'Not now',  # 936
    'Snipload {v} is ready and installs itself as soon as nothing is running.',  # 937
    'Blender is rendering “{title}”',  # 938
    'Image {n} of {all}',  # 939
    'This uses your graphics card, so games may run slower meanwhile.',  # 940
]
