---
title: "Pasa videos por proxy"
date: 2007-08-14T23:48:19-05:00
lastmod: 2008-08-19T18:28:53-05:00
slug: "pasa-videos-por-proxy"
url: "/pasa-videos-por-proxy/"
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
description: "En el post anterior donde puse el documental de paint, puse el embed a través de un proxy conocido como Coral . Esto probablemente los únicos que hallan notado…"
author: "josece"
authors:
  - "josece"
wp_id: 1000
---
En el post anterior donde puse el documental de paint, puse el **embed** a través de un [proxy](http://es.wikipedia.com/wiki/proxy) conocido como [Coral](http://nyud.net). Esto probablemente los únicos que hallan notado son personas que normalmente se conectan en lugares donde tienen puertos bloqueados como oficinas o unas universidades.. como el tec...

como se logra esto? es más sencillo de lo que parece... en la parte del código del video solo tienen que agregar `.nyud.net:8080` justo después del dominio, algo así: `value="http://www.youtube.com.nyud.net:8080/v/fo_QVq2lGMs"`.

En el siguiente video lo aplico también, lo malo es que tarda *un poquito* más en cargar que cuando se ve directamente de [YouTube](/tag/youtube).

<div class="video"><iframe allow="accelerometer; encrypted-media; gyroscope; picture-in-picture" allowfullscreen="" loading="lazy" src="https://www.youtube-nocookie.com/embed/fo_QVq2lGMs" title="Video de YouTube"></iframe></div>

**Actualización**: los videos no se pasan por el feed o [Google Reader](http://reader.google.com) no los sabe interpretar así que volveremos a la forma tradicional de enlazar videos.

Enlace del video: [Justice - D.A.N.C.E.](http://youtube.com.nyud.net:8080/watch?v=fo_QVq2lGMs) | [Youtube.com.nyud.net:8080](http://youtube.com.nyud.net:8080)
