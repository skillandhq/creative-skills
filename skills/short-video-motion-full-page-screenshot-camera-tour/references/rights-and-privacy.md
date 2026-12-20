# Rights and privacy

## What you may tour

- Your own website, or client and portfolio work you are allowed to show. `rights.ownOrPermitted` records that you checked.
- A page usually contains things made by others: stock photos, customer logos, licensed fonts, embedded maps or videos. A licence to use them on the website does not always cover a promotional video. `rights.thirdPartyCleared` records that you checked; when unsure, crop the region out or replace the picture before taking the screenshot.
- The browser and phone frames are plain outlines drawn by this kit. They do not imitate a particular browser or device brand.

## Personal data in screenshots

Look at every screenshot before rendering, especially dashboards, order pages, comment threads and testimonials:

- names, email addresses, phone numbers, postal addresses
- order, invoice and account numbers
- avatars and photos of people who did not agree to appear
- internal figures you would not publish

List each area under `redact` as `{"page": n, "rect": [x, y, width, height]}`. The mask is a coarse mosaic painted on a working copy on your computer before the page is drawn; the original file is not changed, and the copy inside `project/screens/` already carries the mask. Then set `privacy.personalDataChecked` to `true`. Captions that look like they contain an email address or phone number get a note in the report.

## What leaves the computer

The brief text, rectangle coordinates and screenshot sizes are sent encrypted for the planning step and handled in memory only. Screenshots, fonts and rendered files are never uploaded by this kit.

## Publishing

The kit produces files. Uploading, scheduling and posting are done by you on each platform, following its rules for music, links and disclosure.
