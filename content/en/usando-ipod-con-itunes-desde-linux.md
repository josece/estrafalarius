---
title: "Using an iPod with iTunes from Linux"
date: 2008-09-10T15:36:27-05:00
lastmod: 2008-09-10T15:37:30-05:00
slug: "usando-ipod-con-itunes-desde-linux"
url: "/en/usando-ipod-con-itunes-desde-linux/"
type: "posts"
lang_en: true
es_url: "/usando-ipod-con-itunes-desde-linux/"
categories:
  - "Linux"
  - "HowTo"
category_paths:
  - "/category/linux/"
  - "/category/howto/"
tags:
  - "iPod"
  - "iTunes"
  - "DIY"
  - "Linux"
  - "Windows XP"
  - "Virtual Box"
  - "Linux Mint"
  - "Ubuntu"
tag_slugs:
  - "ipod"
  - "itunes"
  - "diy"
  - "linux"
  - "windows-xp"
  - "virtual-box"
  - "linux-mint"
  - "ubuntu"
description: "How do you use USB ports through VirtualBox? One of the most common excuses for not quitting Windows is almost always, \"There's no…"
featured_image: "/wp-content/uploads/2008/09/screenshot.png"
author: "josece"
authors:
  - "josece"
wp_id: 2817
---
[![](/wp-content/uploads/2008/09/screenshot-300x187.png "screenshot")](/wp-content/uploads/2008/09/screenshot.png)**How do you use USB ports through VirtualBox?**

One of the most common excuses for not quitting Windows is almost always, "**There's no iTunes on Linux, what am I going to do with my iPod/iPhone?**", and I include myself. And although there are tons of tools to put music on an iPod from Linux (Rhythmbox, [Amarok](http://amarok.kde.org), GTKPod...) it's just **not the same**.

Today I suddenly got sick of the music on my **iPod**, and I wanted to try using **iTunes** to sync it. I currently use [Linux Mint](http://linuxmint.org) (a clone of [Ubuntu](http://ubuntu.org) that comes with plugins and codecs already installed), so using **VirtualBox** to run a **Windows XP** virtual machine I installed [iTunes 8](http://apple.com/itunes) and tried to get the **iPod** to show up there. The problem is that this feature comes disabled by default in [VirtualBox](http://virtualbox.org), and to make it work you have to do the following:

First you need VirtualBox installed and obviously a virtual machine, usually Windows XP.

To enable USB support, type in a terminal:

`sudo gedit /etc/init.d/mountdevsubfs.sh`

A Gedit window will open, now look for the lines that say:

`#

# Magic to make /proc/bus/usb work

#

#mkdir -p /dev/bus/usb/.usbfs

#domount usbfs "" /dev/bus/usb/.usbfs -obusmode=0700,devmode=0600,listmode=0644

#ln -s .usbfs/devices /dev/bus/usb/devices

#mount --rbind /dev/bus/usb /proc/bus/usb`

You need to uncomment those lines to enable USB... it should look like this:

`#

# Magic to make /proc/bus/usb work

#

mkdir -p /dev/bus/usb/.usbfs

domount usbfs "" /dev/bus/usb/.usbfs -obusmode=0700,devmode=0600,listmode=0644

ln -s .usbfs/devices /dev/bus/usb/devices

mount --rbind /dev/bus/usb /proc/bus/usb`

Now log out and log back in; if it doesn't work, do this:

We need to get the VirtualBox group ID, so we type:

`grep vbox /etc/group`

something like this will show up:

`vboxusers:x:126:jose`

Remember that number. Now we edit the fstab:

`sudo gedit /etc/fstab`

At the very end of this file we paste the lines:

`## usbfs is the USB group in fstab file:

none /proc/bus/usb usbfs devgid=126,devmode=664 0 0`

(obviously replacing 126 with the number from the previous step)

Now edit the mountkernfs.sh file:

`sudo gedit /etc/init.d/mountkernfs.sh`

Paste the following two lines (remember the number), right before where it says:

"# Mount spufs, if Cell Broadband processor is detected"

`## Mount the usbfs for use with Virtual Box

domount usbfs usbdevfs /proc/bus/usb -onoexec,nosuid,nodev,devgid=126,devmode=664`

To apply it, just start the services

`sudo /etc/init.d/mountkernfs.sh

sudo /etc/init.d/mountkernfs.sh start`

No need to reboot, just log out and log back in. If it doesn't work or the USB devices show up grayed out (as if disabled), it's most likely a permissions problem, just start VirtualBox as root.

`sudo VirtualBox`

...For the curious, my laptop is an HP Pavilion dv2000, it has failed on me a lot, but for now it works fine, and the iPod is a 1GB Shuffle G2.

These instructions are based on [the ones from Ubuntu Unleashed](http://www.ubuntu-unleashed.com/2008/04/howto-install-virtualbox-in-hardy-heron.html)
