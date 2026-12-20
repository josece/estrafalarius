---
title: "The 10 commands we use the most"
date: 2007-05-25T01:11:09-05:00
slug: "los-10-comandos-que-mas-usamos"
url: "/en/los-10-comandos-que-mas-usamos/"
type: "posts"
lang_en: true
es_url: "/los-10-comandos-que-mas-usamos/"
categories:
  - "Linux"
category_paths:
  - "/category/linux/"
description: "Browsing 120% Linux I came across this command: history|awk '{print $2}'|awk 'BEGIN {FS=\"|\"} {print $1}'|sort|uniq -c|sort -rn|head -10 Which lets us…"
author: "Oscar Dávila"
authors:
  - "odavilar"
wp_id: 269
---
Browsing [120% Linux](http://rcda.wordpress.com) I came across this command:

`history|awk '{print $2}'|awk 'BEGIN {FS="|"} {print $1}'|sort|uniq -c|sort -rn|head -10`

Which lets us see the 10 commands we've used the most out of the last 500 entered, which is the history default.

My results were:

85 sudo

41 ls

40 cd

33 clear

29 ps

20 ssh

18 showkey

18 kill

17 exit

12 cfdisk

To make the history bigger, just run this command:

`echo "export HISTSIZE=1000" >> ~/.bashrc`
