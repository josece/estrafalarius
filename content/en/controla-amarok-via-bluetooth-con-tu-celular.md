---
title: "Control Amarok, XMMS and Rhythmbox via Bluetooth from Your Phone"
date: 2007-05-17T14:41:59-05:00
lastmod: 2007-05-17T14:55:37-05:00
slug: "controla-amarok-via-bluetooth-con-tu-celular"
url: "/en/controla-amarok-via-bluetooth-con-tu-celular/"
type: "posts"
lang_en: true
es_url: "/controla-amarok-via-bluetooth-con-tu-celular/"
categories:
  - "Música"
  - "Tecnología"
category_paths:
  - "/category/musica/"
  - "/category/tecnologia/"
description: "A few days ago I found a Remuco name program that serves us to use our cell phone as a remote control and to be able to handle Amarok, XMMS and"
author: "Oscar Dávila"
authors:
  - "odavilar"
wp_id: 181
---
A few days ago I found a name program. [**Remuco**](http://remuco.sourceforge.net) that serves us to use our cell phone as a remote and can handle [**Amarok**](http://amarok.kde.org/)**,** [**XMMS**](http://www.xmms.org/) and [**Rythmbox**](http://www.gnome.org/projects/rhythmbox/) from him. I tried it and believe me, it works great.
To see its features and how to install it click on continue reading.
Here’s what we can do with it:

- Change to the next or previous song in the playlist.
- Go to a specific position on the playlist.
- Adjust the volume.
- Qualify the song we're listening to.
- Control the playback status. (Play, pause and stop)

Remuco also shows information about the playlist such as:

- Meta data from the ongoing song (artist, title,...)
- Current playlist.
- Meta dates from all the songs on the playlist.
- The state of reproduction (if reproducing, paused and detained)
- The mode of reproduction (repeat or random)

Remuco..

- It can be used with several devices simultaneously.
- It can be used with any J2ME support device (CLDC ≥ 1.0 and MIPD ≥ 1.0)
- It supports a long number of music players.

To use it you need to download two files, the [client](http://sourceforge.net/project/showfiles.php?group_id=166515&package_id=192194&release_id=497587) and [server](http://sourceforge.net/project/showfiles.php?group_id=166515&package_id=189362&release_id=495641).
The client has to uncompress it, once this has been done we find 3 folders, which are the interfaces, I personally prefer **Simple**, then, you select the interface you want and send it to the cell, you can pass it through bluetooth or with usb cable or as it suits you and then the server has to install it, when installing the server will ask us to have installed *python-dcop*So if we don't have it, we'll have to install it.
Once this is done, the command is used to run remuco
`$ remuco-nombre_de_tu_reproductor`
Now using the client already on the cell phone we connect to the computer, and we will find the chosen interface and ready to control our favorite player. To find out more you can visit the [official page of Remuco](http://remuco.sourceforge.net).
Via [The Modem](http://www.elmodem.com/archivo/2007/04/04/controlar-amarok-via-bluetooth-con-nuestro-celular/)
