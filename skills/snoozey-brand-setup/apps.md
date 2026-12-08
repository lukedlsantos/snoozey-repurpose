# One idea, a version for each app

Read this when `brand.json` lists more than `"instagram"` in `"platforms"`.
Then read the guide in `apps/` for each app the brand turns on, and only
those:

| id in `"platforms"` | guide | the app |
| --- | --- | --- |
| `instagram` | `apps/instagram.md` | Instagram Reels and carousels |
| `tiktok` | `apps/tiktok.md` | TikTok |
| `youtube` | `apps/youtube.md` | YouTube Shorts |
| `x` | `apps/x.md` | X |
| `threads` | `apps/threads.md` | Threads |

No `"platforms"` in `brand.json` means Instagram only, and nothing here
applies.

## The rule

One idea, many versions. Each app has its own crowd and its own job for the
brand, so each version is written for that app. A version is never another
app's text pasted across with the cut moved.

Each guide opens with **who is there** and **what the brand wants from
them**. Those are defaults. If `brand.md` says something different for an app
(under "Where it posts"), the brand wins.

## Video apps share one master

Instagram, TikTok and YouTube Shorts take the same video. Edit once and
export clean:

- No watermark and no app's logo. Each app pushes down a video carrying
  another app's mark.
- No trending song baked in. Keep the voice, natural sound or original audio
  in the master; songs are added per app, close to the posting day, because a
  song picked weeks early may be gone by then.
- 9:16, 1080 x 1920.

The safe box for all three is the one `/snoozey-reels` uses: nothing above
y=230 or below y=1440, the right 230 px clear, about 60 px in from the left.
On-screen text sits in its upper half. Each app covers a little more or less;
the numbers are in each guide and move with app updates, so check the
preview in each app before it is scheduled.

What changes per app is the text around the video (caption, title, search
words, hashtags), the sound, and how it goes out.

## Text apps take the idea, not the video

X and Threads get a written post of the same idea. It is not the Reel's
transcript and not its caption. It is the point of the video, said in
writing, for that app's crowd: usually the opinion or the lesson in one
or two lines, with the specific detail that makes it true. A brand can post
the video on a text app too, but only when `brand.md` says so.

## How each version goes out

The kit never posts or schedules. It marks how each version goes out, in the
words of the scheduler the brand names in `brand.md`. The user schedules.

- **Automatic:** the scheduler publishes it.
- **Notify Me** (Buffer's words): the scheduler sends a reminder to the phone,
  and the person finishes and posts it in the app. Used when a version needs a
  trending song, a paid label or anything only the app can add.
- **By hand:** the app isn't connected to the scheduler, or the plan is out of
  channels. The person posts it from the phone.

Free scheduler plans limit channels and queue size. Read `brand.md` for the
brand's plan. With more apps than channels, say which apps go through the
scheduler and which go up by hand, in every plan.

## Each version in a plan

Every posting line gets one indented line per app it goes to, in the order of
`"platforms"`:

```
tue  reel  problem  "The form worked. Nobody got the email."
  ig   job A caption · search "website contact form" in para 2 · 3 tags
       sound: own voice · Automatic
  tt   "website contact form not sending emails" first · 4 tags
       sound: own voice · Automatic
  yt   title "Why your website form goes nowhere" · 3 tags in description
       By hand
  x    opinion: "A contact form nobody tests is a leak, not a feature." · By hand
  th   question: "When did you last fill in your own contact form?" · By hand
```

## Reading results

Results are read per app, never added together. A view on TikTok, a view on
Instagram and a view on YouTube are counted differently, and each app's goal is
different, so each guide names what to read after.

Platform numbers move. If a guide disagrees with what the app does today, the
app is right; update the guide.
