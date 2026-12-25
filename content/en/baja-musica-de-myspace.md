---
title: "Download Music from MySpace"
date: 2007-08-25T15:02:19-05:00
lastmod: 2007-09-28T13:50:25-05:00
slug: "baja-musica-de-myspace"
url: "/en/baja-musica-de-myspace/"
type: "posts"
lang_en: true
es_url: "/baja-musica-de-myspace/"
categories:
  - "Música"
category_paths:
  - "/category/musica/"
description: "Update: File2hd.com automates the process described in this post. If you tried MySpaceMp3.org when we wrote about it, you’ve probably noticed the site…"
featured_image: "/wp-content/uploads/2007/08/myspace4.PNG"
author: "josece"
authors:
  - "josece"
wp_id: 1098
---
**Update:** [File2hd.com](http://file2hd.com) automates the process described in this post.   
If you tried [MySpaceMp3.org](http://myspacemp3.org) when we [wrote about it](/2007/06/13/descarga-musica-de-myspace/), you’ve probably noticed the site went private a week ago. So if you want to keep downloading music from MySpace, you’ve got a few options...  

1. Download [Myspacemp3 Gopher](http://www.mouseindustries.com/gopher/). It works pretty much like **myspacemp3.org** did, except you enter the [MySpace](http://myspace.com) account ID instead of the artist’s name. The [Gopher](http://www.mouseindustries.com/gopher/) site explains how.
2. The second, slightly *geekier* option involves installing the [Firebug](https://addons.mozilla.org/es-ES/firefox/addon/1843) extension in Firefox, checking the ports, creating an HTML file and downloading the song. Full walkthrough after the jump.

So if you can’t find **song X** in any P2P program or store, give these tricks a shot.  
Say we want a song by German band **Madsen**. We open their [MySpace](http://myspace.com/madsenband) page and fire up Firebug (press F12 or use the Tools menu).  
Go to the **Net** tab and click the song you want in the Flash player.  
A file with a bunch of weird numbers for a name will pop up in the Net list. All we care about is that the address contains something like Music and that the file is bigger than the others, say 1, 2 or 3 MB. Get this far and the song’s in the bag.  
  
![myspace1.PNG](/wp-content/uploads/2007/08/myspace1.PNG)  
  
Right-click what we think is the song and select **Copy Location** to get its URL. Heads up, these URLs are generated every time you visit a profile, so **they expire**.   
  
![myspace2.PNG](/wp-content/uploads/2007/08/myspace2.PNG)  
  
Now open Notepad and type: `<a href="aquí pegamos la dirección que habíamos copiado anteriormente">Cancion</a>`   
Save the file as **cancion.html**. Close Notepad.  
  
![myspace3.PNG](/wp-content/uploads/2007/08/myspace3.PNG)  
  
Open the file in Firefox and you’ll see something like this:  
![myspace4.PNG](/wp-content/uploads/2007/08/myspace4.PNG)  
  
Right-click “Cancion,” select **Save Link As**, save the song and **you’re done!**  
This works on MySpace and on plenty of artists’ **official** sites that let you listen to songs in a Flash player.  
  
Hope this helps. ;-)
