---
title: "Watching Videos Through a Proxy"
date: 2007-08-14T23:48:19-05:00
lastmod: 2008-08-19T18:28:53-05:00
slug: "pasa-videos-por-proxy"
url: "/en/pasa-videos-por-proxy/"
type: "posts"
lang_en: true
es_url: "/pasa-videos-por-proxy/"
categories:
  - "Blogs"
category_paths:
  - "/category/blogs/"
tags:
  - "Proxy"
  - "Firewall"
  - "HTML"
tag_slugs:
  - "proxy"
  - "firewall"
  - "html"
description: "In the previous post where I put the painting documentary, I put the embed through a proxy known as Coral. This is probably the only ones that you find noticed."
author: "josece"
authors:
  - "josece"
wp_id: 1000
---
In the previous post where I put the painting documentary, I put the **embed** through a [proxy](http://es.wikipedia.com/wiki/proxy) known as [Coral](http://nyud.net)This is probably the only people you find noticed are people who usually connect in places where they have blocked ports like offices or universities...
How do you achieve this? is simpler than it looks... in the part of the video code just have to add `.nyud.net:8080` right after the rule, something like this: `value="http://www.youtube.com.nyud.net:8080/v/fo_QVq2lGMs"`.
In the next video I apply it too, the bad thing is it takes *A little bit.* more to load than when you see directly from [YouTube](/tag/youtube).

<div class="video"><iframe allow="accelerometer; encrypted-media; gyroscope; picture-in-picture" allowfullscreen="" loading="lazy" src="https://www.youtube-nocookie.com/embed/fo_QVq2lGMs" title="Video de YouTube"></iframe></div>

**Update**: videos are not passed through the feed or [Google Reader](http://reader.google.com) He doesn't know how to play them, so we'll go back to the traditional way of linking videos.
Video link: [Justice - D.A.N.C.E.](http://youtube.com.nyud.net:8080/watch?v=fo_QVq2lGMs) | [Youtube.com.nyud.net:8080](http://youtube.com.nyud.net:8080)
