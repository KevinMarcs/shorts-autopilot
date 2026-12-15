# Fonts

Drop `.ttf` / `.otf` files here. Stage 06 passes this folder to ffmpeg/libass (`fontsdir`), so any font whose family name matches `captions.font` in your channel config will be used. If the font is missing, libass falls back to a system font and the video still renders.

Free options with open licenses: https://fonts.google.com (for example Poppins, Anton, Playfair Display, all SIL Open Font License). Download them yourself and keep their license files next to them.
