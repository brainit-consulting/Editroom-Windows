import recording as r,subprocess as sp
for corner in ('Top left','Bottom right','Top right','Bottom left'):
 g=r.compose('color=black:s=640x360',True,corner,25)
 b=sp.check_output(['ffmpeg','-v','error','-f','lavfi','-i','color=red:s=320x180','-filter_complex',g,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
 for x,y,label in [(50,50,'Top left'),(590,50,'Top right'),(50,310,'Bottom left'),(590,310,'Bottom right')]:
  assert (b[(y*640+x)*3]>180)==(corner==label)
print('All four corners decoded correctly')
