---
title: "Los 10 comandos que más usamos"
date: 2007-05-25T01:11:09-05:00
slug: "los-10-comandos-que-mas-usamos"
url: "/los-10-comandos-que-mas-usamos/"
categories:
  - "Linux"
category_paths:
  - "/category/linux/"
description: "Visitando 120% Linux me encuentro con el siguiente comando: history|awk '{print $2}'|awk 'BEGIN {FS=\"|\"} {print $1}'|sort|uniq -c|sort -rn|head -10 El cual nos…"
author: "Oscar Dávila"
authors:
  - "odavilar"
wp_id: 269
---
Visitando [120% Linux](http://rcda.wordpress.com) me encuentro con el siguiente comando:

`history|awk '{print $2}'|awk 'BEGIN {FS="|"} {print $1}'|sort|uniq -c|sort -rn|head -10`

El cual nos permite ver cuales son los 10 comandos que más hemos utilizados de los últimos 500 introducidos que es el default del history.

Mis resultados fueron:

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

Para hacer más grande el history, basta con ejecutar el siguiente comando:

`echo "export HISTSIZE=1000" >> ~/.bashrc`
