# Transcript - "I Built The Ultimate AI Agent Operating System"

- Video: https://www.youtube.com/watch?v=ekrhVD8M9QE
- Channel: Jordan Rafealov
- Duration: 1550.234 s (25:50)
- Source: YouTube auto-generated English captions (`en-orig`), downloaded via yt-dlp on 2026-11-29.
- Provenance: `source/source.en-orig.json3`, 683 caption events converted verbatim, no cleanup or correction applied.
- Status: machine-transcribed speech. It is supporting evidence only. Words may be wrong; frames are the primary evidence for visual claims.

## Timestamped utterances

[00:00.32] This is the ultimate AI agent operating
[00:03.44] system that I have built from scratch.
[00:05.92] Here you can see I've loaded in
[00:07.36] Grockbot, Claude, Gemini, and Codeex all
[00:10.40] in one place. You can also see that I
[00:13.20] have a 3D view of all of my AI agents as
[00:16.40] they move around the office. I even have
[00:18.72] a tracker that tracks every single input
[00:21.36] across every day over a 100 days. And in
[00:24.40] here, I have a custom digital product
[00:27.20] suite that I use to build digital
[00:29.60] products and sell online. On top of
[00:32.00] that, I have hundreds of different AI
[00:34.08] tools like the AI thumbnail generator,
[00:36.48] which by the way generated the thumbnail
[00:38.80] for the video that you are watching
[00:40.32] right now. And I have loaded the AI
[00:42.80] systems library with hundreds and
[00:44.72] hundreds of skills that all of my agents
[00:47.68] and all my AIs can have access to all in
[00:50.56] one place. On top of that, we can also
[00:53.04] toggle to dark mode because why not? So,
[00:55.44] in this video, I'm going to take you
[00:56.64] behind the scenes and show you exactly
[00:58.24] how I built everything step by step. And
[01:00.88] then I'm going to show you all the tools
[01:02.64] that I've plugged into this operating
[01:04.48] system. And then at the end, I'm just
[01:06.24] going to give you the prompts so you can
[01:07.92] do exactly the same thing for yourself
[01:09.76] completely for free. So, I really think
[01:11.92] that I have built the ultimate AI agent
[01:14.40] operating system. I've taken Grockbot,
[01:17.12] Claude, Gemini, and ChatgPT, and I have
[01:20.56] put them all into one place. And I'm
[01:22.72] also going to load in Hermes so that it
[01:25.28] can orchestrate everything for me, and
[01:27.68] then give tasks to all these different
[01:29.68] AIs. So, today I want to go over the
[01:32.08] foundation. I want to show you all the
[01:33.68] open- source tools that I built this off
[01:35.44] of, how I plugged in every AI, why I
[01:38.56] created a memory bank brain, and how you
[01:40.72] can do the same. And then all the tools
[01:42.64] inside. I'm going to show you them one
[01:44.08] by one and show you all the cool
[01:45.36] features that are inside those tools.
[01:47.28] And then I'm going to show you the
[01:48.40] systems to actually make money, right?
[01:50.16] The product suite, the thumbnail studio,
[01:52.00] all the skills, the trackers, and then
[01:53.68] I'm going to show you how I kept
[01:55.04] everything safe with proper security.
[01:57.52] And then I'm just going to give you the
[01:58.64] prompts so you can build the same thing.
[02:00.40] Now, maybe you can relate to this, but
[02:02.16] the problem that I was facing is that I
[02:04.32] have like two Grockbot accounts, I have
[02:06.48] two Claude accounts, I have a Gemini
[02:08.16] account, I have a Codex account, I have
[02:09.68] a Metamuse account, and God knows how
[02:11.20] many other accounts I have. and every
[02:13.20] day I have to like toggle between
[02:15.12] things. And so I just wanted to bring
[02:17.04] everything all in one place where all of
[02:19.20] the context lives so I could just have
[02:21.52] all of my AIS work for me without having
[02:24.00] to switch hundreds of tabs and push and
[02:26.48] pull different context. So that's
[02:28.72] exactly what I have done. Now, let me
[02:30.80] just hop over here and just show you how
[02:32.72] simple this is. So I have just one box
[02:35.52] now where I type everything that I need
[02:37.68] and then it'll either auto go through
[02:40.08] whichever engine I want. I can ask it to
[02:43.12] be in a chat or I can give it an agentic
[02:46.08] question or a task and it'll perform
[02:48.56] that for me. So let's just say auto.
[02:51.28] What is the best cat in the world? And
[02:56.00] it'll automatically route it through
[02:58.24] Claude because it sees it's a simple
[03:00.16] question. And then after a few seconds
[03:02.24] it'll just output everything the same
[03:04.08] way that it would within Claude. If I
[03:06.16] ask it to uh send an email to my VA
[03:12.72] saying your invoice is paid. You can see
[03:16.32] down here it is tightening up the
[03:18.00] wording and it is routed it through
[03:20.32] claude and it has written all of this
[03:22.40] out for me. And here is everything. I
[03:24.48] can click approve and it'll send it out
[03:26.64] for me. So, it was really important for
[03:28.72] me that I just had one place where I
[03:30.48] could just put in one task and all of it
[03:32.88] would be automatically routed through
[03:34.72] the different AIS. But what's even more
[03:37.20] important is that I have one vault with
[03:39.60] every single key and all of my APIs in
[03:42.64] one place, which is so painful when I
[03:46.00] have five or six or seven different AIs
[03:48.56] and I need to take 35 different API keys
[03:51.92] and paste them all into every single
[03:54.16] one. Now, I know that there are
[03:55.44] solutions out there. I just don't like
[03:56.88] any of them. I don't like the way that
[03:58.24] they work. So, I built my own solution.
[04:00.96] Now, hopping into connections on the
[04:02.96] left hand side. We can see everything
[04:05.36] connected all in one place. All of the
[04:07.76] model APIs you can see connected here.
[04:10.08] All of the agents are connected here.
[04:12.72] So, all of the services here. I can see
[04:14.56] Ampify, AI, Arc, Instantly, Warp,
[04:17.12] Higsfield, Lovable, they're all able to
[04:19.44] be connected right here. And the good
[04:21.60] news is once I've connected them here, I
[04:23.76] don't need to go and connect them across
[04:25.20] all the different AIS. And it's as
[04:27.28] simple as let's say I want to connect
[04:28.56] Higsfield. I come to connect and then I
[04:31.60] go to add key over here and then I paste
[04:34.88] in the key. And then I can run a test
[04:37.12] and it'll tell me everything is running.
[04:38.88] Now, a lot of the stuff I'm running here
[04:40.48] is a demo because I don't want to reveal
[04:42.72] any keys or private information. So this
[04:45.28] is really beautiful. Now you just paste
[04:47.28] the key one time. It's sealed and locked
[04:50.00] for you. and then it's shared between
[04:51.92] all of the different AIs. However, I
[04:54.24] don't want just AI. I want AI agents and
[04:57.28] I want to be able to spin up sub agents.
[04:59.92] So, I built that too. Now, now it is
[05:02.40] just the first version and the second
[05:04.48] version that'll likely come out next
[05:06.32] week. I'm going to integrate Hermes. So,
[05:08.72] Hermes is going to be built into every
[05:11.36] single dashboard and it's going to be
[05:12.88] the orchestrator agent to run every
[05:15.36] single thing. Also, Grockbot will be
[05:17.60] able to be an orchestrator agent if you
[05:19.68] wish. So, the way we see that is we come
[05:21.84] to agents and then we can just come here
[05:24.40] and click new agent. Now, I can give it
[05:27.20] like a different color and a different
[05:28.88] icon or whatever and I can call it test
[05:31.28] 2. I can even upload a soul.md file if I
[05:34.88] want. And so, on the back end, I can
[05:36.88] choose if this is a Grockbot or this
[05:39.60] will be Hermes. So, for the sake of the
[05:41.84] demo, we will choose Grockbot. But in
[05:43.60] the future, you will have the choice of
[05:45.20] either Hermes or Grockbot or hopefully
[05:48.16] Muse and ChatgPT dots. I can figure out
[05:51.04] how to integrate all of that into here.
[05:53.04] But that'll be the next iteration. So
[05:54.88] this will all just be on Grockbot. And
[05:57.04] so I will just say so I come down here
[05:59.20] and I tell it its task, right? Every
[06:01.20] morning your task is to read my emails
[06:03.36] and reply to the urgent ones. I can spin
[06:05.92] up different sub aents or I can this is
[06:08.40] like a maximum, right? So I come down to
[06:10.72] here. It means that it works alone. And
[06:12.88] then I can even choose which tools it
[06:14.88] has access to. So if I want to give it
[06:16.48] access to the browser, my email drafts,
[06:19.28] my routines, I can do all of that. And I
[06:21.92] just go create agent. And so now we have
[06:24.48] a agent spun up. And now we just run the
[06:27.92] agent. And so it'll run everything and
[06:30.16] it'll do the routine. Again, this is
[06:31.84] just a quick demo. But on top of that, I
[06:34.40] wanted to see where the agent actually
[06:36.80] is in the workflow, what they're working
[06:38.96] on, and if there's anything that they're
[06:40.64] waiting on me before they're able to
[06:43.04] continue with the task. And so this is
[06:45.52] the bot city that I have built out,
[06:47.52] which is a lot leaner than the one that
[06:49.20] I have built before. And I also built a
[06:51.92] simple KBAN board here if you don't want
[06:54.08] it all visualized nicely for you. So I
[06:56.56] think that's pretty cool. And again, we
[06:57.84] can toggle between dark mode and light
[07:00.00] mode. I might do some dark mode here.
[07:02.16] easier on the eyes. So, this is the
[07:04.08] dream, right? We have one agent running
[07:06.56] everything. So, this is what I've kind
[07:08.24] of been doing manually, but I've had to
[07:10.16] build like GitHub bridges and Cloudflare
[07:12.96] tunnels and do all this stuff. So, no
[07:15.20] more of that. All in one place, all
[07:17.28] sleek and super fast and easy to use
[07:19.68] with a beautiful UI. And then I also ran
[07:22.32] into this problem. AI don't share notes,
[07:26.08] right? And so for me to fix this problem
[07:28.64] before, because I have two Grockbot
[07:30.56] accounts, I created a GitHub in the
[07:33.28] cloud and then I push and I pull all the
[07:36.16] context from one account to the other
[07:38.16] account. But man oh man, that gets very
[07:41.20] tiring very quickly. And if I'm in the
[07:43.28] middle of something, it's hard for me to
[07:44.88] stop, push, wait 5 to 10 minutes, and
[07:47.28] then go over to the other one, pull, and
[07:49.44] wait another five minutes. And now I
[07:51.04] have all the context. It's just easier
[07:52.40] for me to pay Elon Musk another $50. So
[07:55.52] the way I solved that is I created one
[07:58.08] brain for all the AIS. So one central
[08:01.76] nervous system with all the context
[08:04.00] about me in my business, all of the
[08:06.00] skills that I've loaded in, all of the
[08:08.24] directories, every single note and every
[08:10.64] memory, all the hard rules, all the
[08:13.04] frameworks, all the guard rails,
[08:15.04] everything all in one place that can be
[08:17.44] accessed by all the AIS. So inside of
[08:20.16] the agent OS, we call that the brain.
[08:23.04] And so that is on the lefth hand side
[08:24.80] panel here. And the easiest way to do
[08:27.12] all of that, yes, you can use obsidian.
[08:29.28] Yes, you can use notes and a whole bunch
[08:31.04] of other things. But I think the best
[08:33.12] way of doing this is with GitHub. So we
[08:35.60] can come up here, we can connect our
[08:37.44] GitHub. And then I've already loaded
[08:39.44] everything in. It'll pull all the repo.
[08:41.68] And I'll say use that particular repo.
[08:44.24] All right. So now you can see it's
[08:45.76] pulled in all the context here. We've
[08:47.60] got 100 day challenge about Jordan about
[08:50.64] the AI system society my brand voice
[08:53.20] rules business overview right ideal
[08:56.32] customer profile all my AIs have all the
[08:59.36] context they ever need and now on top of
[09:02.08] that I have created I don't know like 40
[09:04.96] or 50 different actual tools but they
[09:07.60] all live in different places right I
[09:10.32] have been sharing it with the community
[09:12.00] with zip files but the problem with that
[09:14.48] is when I share a zip file with somebody
[09:16.96] and then I go and I make an adjustment
[09:18.72] to that system or that tool. I need to
[09:20.96] then go and reshare that tool with them.
[09:23.12] I wanted to put all of those tools all
[09:24.96] in one place for everybody to use. So on
[09:28.16] the left here, I can come to tools and
[09:30.32] then I can see I've got the offer
[09:32.00] builder or the ICP research and they all
[09:34.48] run on slightly different tools because
[09:36.96] the offer builder runs better with
[09:38.72] Claude, the ICP research runs better
[09:40.88] with Gemini, and then the script writing
[09:43.04] works better with Grockbot. And so this
[09:45.28] is just a taste of the tools, right? And
[09:47.44] some of these are just demos. So the
[09:49.60] offer builder, I can come in here and I
[09:51.28] can fill all this out with stuff. So
[09:53.28] let's say I want to create an offer for
[09:54.96] local dentists and I want to set up an
[09:56.56] AI front desk and I want to build the
[09:58.80] same setup for my cousin's clinic as a
[10:00.88] favor. Nothing is paid yet and this is
[10:02.80] the price range. And then I run the
[10:04.48] offer builder and then it gives me all
[10:06.72] deliverables. And then it tells me why
[10:08.48] it's worth it, the outcome, the price
[10:10.48] letter, front end, risk reversal, name
[10:13.12] ideas, all of that stuff all in one
[10:16.24] place. And then if I really want, I can
[10:18.48] download all the uh markdowns and the
[10:20.64] JSON files here. And then I wanted to
[10:23.04] see like how much was I actually
[10:24.96] spending because my phone keeps buzzing
[10:27.44] every time I'm using Rockbot and it's
[10:29.20] like boom, another $50 spent. Boom,
[10:31.44] another $50 spent. Boom. Another $50
[10:34.08] spent. And I'm like, I really should
[10:36.16] open up another account, but I can't be
[10:38.64] bothered. Uh, it's just $50. All right.
[10:40.64] So, I want to actually see like what am
[10:42.40] I actually spending? Cuz this month,
[10:44.80] believe it or not, I have spent $2,500
[10:49.52] on Grockot extra usage. Okay? And so,
[10:53.04] like, I just want to actually show you
[10:54.40] here. I've spent $2,24
[10:58.64] this month on extra usage for Grockbot
[11:01.92] building all of these tools and running
[11:03.84] all these systems. So, if you're here
[11:06.00] for it, like and subscribe. So, coming
[11:09.04] back over to the AI agent OS and we can
[11:11.84] come down to subscriptions and I can see
[11:14.08] all of the subscriptions for everything
[11:16.00] loaded in here all in one place. So, I
[11:18.72] can see how much money I'm spending on
[11:20.08] Claude. I haven't loaded in the other
[11:21.60] ones yet, but I can just come here. I
[11:23.52] can click add subscription and then I
[11:25.68] can do all of it there. Now on top of
[11:27.68] that I want to talk about the money
[11:29.44] making things that are built into this
[11:31.60] operating system. So the first one is
[11:33.76] how you can start a online business and
[11:36.56] sell a service which in my opinion is
[11:38.96] the best business for a brand new person
[11:41.60] to start to make the most money the
[11:44.00] fastest. So, inside my premium
[11:46.48] community, we have something called the
[11:47.84] 100 day challenge where I give you every
[11:50.32] single thing that you need to do on a
[11:52.00] daily basis over a 100 days to acquire
[11:55.04] your first client guaranteed or you get
[11:57.92] all your money back. And so, that is
[11:59.84] inside the AI system society. I will
[12:02.08] leave it the first link in the
[12:03.52] description, but basically in the
[12:05.60] classroom, every single thing here is
[12:07.76] designed to help you sign your first
[12:09.84] client, make you money online. And so,
[12:12.32] we come to the 100 day challenge, right?
[12:14.24] Right? And so you can see that
[12:15.52] everything is broken down here. Mindset,
[12:18.08] technical setup, day 1, day 2, day
[12:20.40] three. So there are specific things that
[12:22.32] you need to do on let's say day three
[12:24.80] for example. Like I want you to block
[12:26.96] out the first four hours of the day and
[12:29.36] I want you to work on the things that
[12:30.88] move the business the most, right? And
[12:33.04] so there are a whole bunch of tasks that
[12:35.12] you need to do. And on top of that, all
[12:37.04] my custom Grock bots are here. All my
[12:38.80] custom Grockbot skills, all my clawude
[12:41.20] skills, all my AI systems, all the
[12:43.52] content systems, paid ad systems, launch
[12:45.76] systems, weekly calls, all that good
[12:47.28] stuff is here. And actually, because
[12:49.20] it's Black Friday right now, we're
[12:51.36] having a crazy sale where you can get
[12:53.44] access for just $39 a month. If you
[12:55.92] happen to be watching on Black Friday
[12:58.00] weekend, Cyber Monday weekend, then make
[13:00.16] sure you get access before it's gone for
[13:02.48] good and you join 500 different winners
[13:05.12] like for example Sam here who just
[13:07.76] closed a 35 location franchise network
[13:10.24] deal and he closed two more deals just a
[13:12.72] couple days after or Thomas here closing
[13:15.20] his deal or Osman here closing his deal.
[13:18.08] Ryan here closing his first deal,
[13:20.32] Mikulas closing his third deal and it
[13:22.96] just goes on and on. I suggest you
[13:24.72] actually go to the about page and like
[13:26.48] listen to some of these case studies and
[13:28.64] hear from their experience what it was
[13:30.64] like inside the AI system society.
[13:32.64] Anyway, if you want to check that out,
[13:34.16] that is the first link in the
[13:35.68] description. This deal will not last for
[13:37.84] long, so make sure you get it. Well,
[13:40.00] someone just got it. [laughter]
[13:42.24] Right. So, all of that I needed a place
[13:44.64] to track all of that and to give it to
[13:46.88] you guys who want to do the same thing.
[13:49.36] And so here is the tracker with this
[13:52.08] beautiful 100 days broken down in front
[13:54.24] of you because honestly it only takes a
[13:56.96] 100 days to completely change your life.
[13:59.28] If you haven't watched my start a
[14:01.76] one-person business with Grockbot, I
[14:03.76] talk about all the frameworks and all
[14:05.36] the steps that you need to do and I give
[14:07.36] you all of the stuff that you need to do
[14:08.96] for free to get your first client over a
[14:11.28] 100 days and scale on your way to
[14:13.28] $10,000 a month. I've done it four times
[14:15.92] now, so I know you can do it, too. Then
[14:18.32] the next thing is if you don't want to
[14:20.08] sell a service, what about selling a
[14:22.32] digital product, right? And so many of
[14:24.48] you guys might have seen Iman Gazi come
[14:26.64] out the other week and crush it with his
[14:28.80] digital product release. So I wanted to
[14:31.20] create something similar that people who
[14:33.20] didn't have $2,000 could still use. And
[14:36.08] that's why I built the digital product
[14:37.84] suite. Now you guys have been loving it,
[14:39.76] but again, I didn't want all these tools
[14:41.60] scattered around the place. I wanted
[14:43.20] everything allinone. So that's exactly
[14:45.68] what we did down here. You can see the
[14:47.60] digital product suite. Now, if you have
[14:50.72] watched that video, you will see that I
[14:52.56] have gone through an entire process and
[14:54.88] shown you how it all works. So, I won't
[14:56.32] bore you with all the details, but you
[14:58.08] can see that this is hooked up to Opus
[15:00.00] and you just drop in your key and Ampify
[15:02.16] and you drop in your key. It goes
[15:03.92] through helping you pick an idea, seeing
[15:06.24] exactly what to sell, picking your
[15:08.72] buyers, building a product plan,
[15:11.12] actually building the ebook out, and
[15:13.28] using Higsfield to create these amazing
[15:15.36] images. and then adding a creator voice.
[15:17.92] So, finding a creator and looking
[15:20.56] through their reels and then putting all
[15:22.64] of the text in the book in the same
[15:24.64] style and tone of that creator and then
[15:27.20] now you have a product ready to sell.
[15:29.36] You can start finding buyers and doing
[15:32.00] outreach and that's all built into this
[15:34.32] tool as well. Now, I will admit it's not
[15:36.64] like perfect. It definitely needs some
[15:38.64] work, but man, it does not cost $2,000.
[15:42.48] And down here, you can do the same thing
[15:44.08] with Airbnb photos or ad remakes. And
[15:46.96] so, we can come here and we can see it
[15:49.20] pulls in all these different Airbnb
[15:51.28] listings. And then we spot weak photos,
[15:54.08] for example. And then we fix one photo
[15:56.32] for free. And then we send that to the
[15:58.56] client. We message the person and we
[16:00.32] say, "Hey, do you want me to do this for
[16:01.84] all of your listings?" And then we get
[16:03.92] paid by publishing everything to
[16:06.48] And then we share the invoice with them.
[16:08.16] So all of that can now be done inside
[16:10.80] the AI agent OS in the digital product
[16:14.16] suite tab. So now you can either sell a
[16:16.80] service or you can sell a digital
[16:18.80] product. Both of them are fantastic. If
[16:20.88] you're a brand new beginner and you want
[16:22.56] to make the most amount of money
[16:23.84] possible, sell a service with the 100
[16:25.84] day challenge. Or if you want to sell a
[16:27.84] digital product, then you can use the
[16:29.44] product suite to spin up a product. But
[16:31.44] it'll be a little bit of time and effort
[16:33.68] before you make your first dollar. And
[16:35.76] then what I have realized just today, in
[16:38.24] fact, I crossed 22,000 subscribers. So,
[16:41.12] first of all, thank you guys so much for
[16:43.20] subscribing. And if you are watching
[16:44.96] this and you're not subscribed,
[16:46.56] subscribe. Come on. We have blasted
[16:49.20] through every target that I have set and
[16:52.00] I'm hoping to get to 30,000 by the end
[16:54.00] of the year. So, please hit subscribe.
[16:56.00] It costs you nothing. And if you enjoy
[16:58.00] these videos, I would appreciate it so
[17:00.40] much. It's the reason that I wake up
[17:02.08] every day and I spend eight nine hours
[17:04.16] on these videos. So, I have gone allin
[17:07.44] on YouTube obviously and just today
[17:10.40] YouTube paid me $5,500
[17:13.36] in AdSense. And so, another way that you
[17:16.72] can make money with all of these tools
[17:19.04] is by building a personal brand and
[17:21.52] monetizing it through things like
[17:23.36] YouTube. And so what I have also built
[17:25.76] into this AI operating system is a bunch
[17:29.04] of my content systems. For example, the
[17:31.76] AI thumbnail studio which created the
[17:34.00] thumbnail that you clicked on for this
[17:36.48] video which if you want to access that
[17:38.64] is just here the AI thumbnail studio and
[17:41.60] it's loaded with a whole bunch of
[17:42.96] different inspiration and it's so
[17:44.72] beautiful to use. I can come here and
[17:46.40] then I can just type in a simple prompt
[17:49.12] here. Let's say we just leave this
[17:50.80] exactly as it is. I can choose my face
[17:53.28] here. I can choose how many different
[17:55.12] renders. I can choose 2K, 4K. I can even
[17:58.24] choose the different models. They're all
[17:59.84] loaded up. Let's say I just want to
[18:01.68] create one simple thumbnail. Just swap
[18:04.40] my face out. I can just click one button
[18:07.44] and in like 10 seconds, it'll output a
[18:09.76] photo for me. And so, just like that,
[18:12.16] you can see that it's put my face in
[18:14.56] here and reit everything. Now,
[18:16.80] obviously, we don't want to just
[18:18.48] literally copy paste. we want to add a
[18:20.64] little bit of our own spice and so I
[18:22.32] would go in I would make this a little
[18:23.84] bit better but I just want to show you
[18:25.60] like how simple it actually is and it's
[18:27.92] all in one place now so on top of that I
[18:30.88] have created probably 400 500 different
[18:34.72] claude skills Grockbot skills right
[18:37.04] every time I go through a process and I
[18:39.60] don't want to repeat the same process I
[18:41.60] save it as a skill and I put it in my
[18:43.92] library but what if I want to share it
[18:45.84] with all my different AIs and all of my
[18:47.84] AI agents well now I can because I've
[18:50.24] got one gigantic library with all the
[18:53.44] skills and tools that all the AIs can
[18:56.08] have access to. And so if we hop back
[18:58.32] into the AI agent OS here, we can scroll
[19:00.88] down and we can see that they are all
[19:03.36] segmented into different categories down
[19:05.52] here or we can just open up the entire
[19:07.76] library in the AI systems library here.
[19:10.96] And we can toggle all of these and we
[19:13.52] can find exactly what we need. Or we can
[19:15.76] just go through every single category we
[19:18.32] want. And we can see let's say the let's
[19:21.52] say the money model skill, right? So our
[19:24.56] goal is to generate $5,000 a month. This
[19:27.44] is how much we charge per client. We can
[19:29.60] run it on Claude or Grockbot and then we
[19:32.00] can process the entire thing and then
[19:34.00] the skill will run for us, right? And so
[19:36.96] we can either come in and we can use
[19:39.04] this tool or we can ask directly in the
[19:41.92] chat and then the AI will go and pull it
[19:44.40] from the library because it's connected
[19:46.40] to the same brain and it will be able to
[19:48.64] use that skill. So like I mentioned the
[19:51.28] old way was me putting a zip file in the
[19:53.60] AI system society. So if we scroll down
[19:55.92] here you can see I rebuilt Imanazi's
[19:58.56] $2,000 AI system for free. What I have
[20:01.04] given to people is this digital product
[20:03.36] suite that they can download. However, I
[20:05.52] have had to update it multiple times
[20:07.68] because you guys have given me feedback
[20:09.28] and you wanted this change and there's
[20:11.20] this bug, which is totally fine. But the
[20:14.24] problem is I have to re-upload it and
[20:16.32] then everyone has to reddownload
[20:18.08] everything. But now instead, the AI
[20:21.60] agent operating system is a live
[20:24.24] functioning app that you can access
[20:26.48] right now where everything inside it is
[20:29.36] updated in real time for everybody all
[20:32.24] at once. And all I have to do is push a
[20:34.00] button. So if you are in the AI system
[20:36.08] society, you just need to go to the link
[20:38.24] in the school group and then you just
[20:40.32] need to put your email address in that
[20:42.72] you use to sign up to school. It'll run
[20:45.36] a bunch of checks to make sure you're a
[20:46.96] member and then it'll give you a private
[20:48.56] code. You put that code in and now you
[20:50.88] have access to the operating system
[20:53.28] completely for free. So for example, you
[20:55.84] will be met with something like this,
[20:58.16] right? And then you come and you enter
[20:59.92] your email address and you click on send
[21:02.56] my sign-in link. And then you just go to
[21:05.28] your inbox and you paste in the code.
[21:07.68] I'm not going to give you a code on this
[21:09.52] video, but basically this is what it
[21:11.04] will look like. And then you will log
[21:12.56] into your own actual operating system
[21:15.52] with everything clean and you can load
[21:17.68] in all your APIs. But you're probably
[21:19.92] asking, is it safe? So that's exactly
[21:22.16] what I'm going to show you, how I built
[21:23.92] it and how I secured everything next.
[21:26.48] So, the way that I built this was I
[21:28.48] started with a whole bunch of
[21:30.00] open-source tools to build the base
[21:32.56] because I'm not a programmer. I don't
[21:34.08] want to vibe code something that's like
[21:35.76] spaghetti code, right? And so, I use
[21:38.16] Nex.js. I use React, TypeScript,
[21:40.56] obviously, Tailwind, and then this thing
[21:42.88] called Shad CN/ UI, something called
[21:46.08] Drizzle. Now, these are all the tools
[21:47.84] that I use to publish everything. So,
[21:50.24] Visel, Neon, Resend Pro, Upstash,
[21:54.40] Sentry, and GitHub. And these are all
[21:56.80] the security protocols that I'm running.
[21:59.28] So, all the keys are sealed. Every
[22:01.92] member has a sealed vault that is not
[22:04.96] accessible by me or by any other user.
[22:07.76] Only the last four characters of certain
[22:09.92] things are shown, right? We have rowle
[22:12.72] security. You can only see your rows. We
[22:15.36] have strict headers, so blocks, frames,
[22:17.52] and bad scripts. We have server
[22:19.44] confirms. So big actions are always
[22:21.44] checked twice. And then there is a
[22:23.12] master key with an encryption. And then
[22:25.60] I spent several days getting AI to try
[22:28.16] and brute force it and penetrate it from
[22:30.24] different ways and it just simply
[22:32.00] couldn't. Right. And in the process it
[22:33.68] found some bugs. We fixed those. We
[22:35.60] penetrated it again. I think it ran
[22:37.60] something like 1,400 tests over multiple
[22:40.64] days and you can see it passed with
[22:42.40] flying colors. So if you want to build
[22:44.40] the same thing for yourself, if you want
[22:46.32] to build the ultimate dashboard, the
[22:48.64] ultimate operating system for yourself,
[22:50.96] I am going to give you the prompt in
[22:52.40] just a second. I would suggest that you
[22:53.92] copy this prompt and that you paste it
[22:55.84] in and then you let it loop for multiple
[22:58.48] days and you let it improve because I
[23:00.64] have spent, I don't know, maybe $1,000
[23:02.96] in extra usage tokens, letting Fable
[23:05.76] build this and then letting Grockbot go
[23:07.76] and check it and then feeding it back to
[23:09.52] Fable and then feeding it back to Claude
[23:11.92] and then they built like this ultimate
[23:14.08] system together, right? So that's what I
[23:16.48] would suggest. So guys, if you want this
[23:19.20] entire prompt of which you can see it is
[23:22.16] unbelievably
[23:24.64] comprehensive to get you as close as
[23:27.04] possible to the operating system
[23:29.52] dashboard that I have built. I'm going
[23:31.68] to leave everything for free inside the
[23:33.92] dopamine digital school group. That is a
[23:35.92] second link in the description. So this
[23:37.68] is my free group with 18,000 plus people
[23:40.48] and every day I drop different
[23:42.08] templates, different free things,
[23:44.16] different Grock bots. All of the stuff
[23:46.48] here is completely for free. I will
[23:48.56] leave that pinned to the top here.
[23:50.64] However, if you want the most powerful
[23:52.64] tool that I have ever released. If you
[23:55.28] are a part of the AI system society, you
[23:57.68] just enter your email, you get a code,
[23:59.36] and then you can log in as long as
[24:00.96] you're a member of the AI system
[24:02.96] society. You'll get all of the auto
[24:04.96] updates, all of the new releases, all
[24:06.96] the new tools that are coming. Every
[24:08.56] single thing that I am building is going
[24:10.88] into this AI agent OS. And so if you
[24:14.88] want not only the AI agent OS, but you
[24:17.60] want all of the Grock bots, all the
[24:19.60] Claude systems, hundreds of different AI
[24:22.72] skills, weekly group calls, the 100 day
[24:25.52] daybyday course to sign your first
[24:27.76] client, guaranteed all your money back,
[24:30.00] as well as all the bonuses, and well as
[24:31.68] all the other juicy stuff that's coming,
[24:33.60] then the AI systems society is for you.
[24:36.72] Come and join 500 members at the lowest
[24:39.20] price it's ever going to be for the next
[24:41.52] couple days only. Only 39 bucks a month
[24:44.24] thanks to the Black Friday sale. So make
[24:46.56] sure you check that out. That is the
[24:48.40] first link in the description. I hope I
[24:50.96] get to see you inside on the weekly
[24:52.64] calls. And also next week I'm running a
[24:54.88] workshop where I talk about how I built
[24:56.80] my own personal brand. Exactly what I
[24:59.28] have done on YouTube to get millions of
[25:01.44] views in one month and go from 6,000
[25:04.80] subscribers to 22,000 subscribers in
[25:07.20] like 40 days or something. All of that
[25:09.44] is going to be packaged exclusively
[25:11.20] inside the AI system society. Next week
[25:13.76] I'm running a private workshop in there.
[25:15.52] So if you want access to that as well
[25:17.20] and I have all these types of workshops
[25:19.04] coming every other week or so. So I'll
[25:21.52] see you guys inside. Right, thank you
[25:23.28] guys so much for watching. If you
[25:25.12] enjoyed this video, please like and
[25:27.28] subscribe. If you do not join the AI
[25:29.36] system society and you want to support
[25:31.04] the channel, subscribe, guys, because
[25:33.12] man, this video took me so long and it's
[25:36.16] like 5 in the morning when I'm filming
[25:38.96] this because I was not going to go to
[25:41.20] sleep until I put this out. So, if you
[25:43.28] appreciate that, hit the like,
[25:45.36] subscribe, and I will see you in the
[25:47.68] next one. Strength and honor, brother.
