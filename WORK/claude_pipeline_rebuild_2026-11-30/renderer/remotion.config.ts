import {Config} from '@remotion/cli/config';

// Encoding defaults copied from the KQ project (jpeg q95, h264 crf16, yuv420p, concurrency 2).
// The public dir is NOT set here: tools/render.mjs passes --public-dir from plan.publicDir.
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(95);
Config.setCodec('h264');
Config.setCrf(16);
Config.setPixelFormat('yuv420p');
Config.setConcurrency(2);
Config.setOverwriteOutput(true);
if (process.env.REMOTION_BROWSER) {
  Config.setBrowserExecutable(process.env.REMOTION_BROWSER);
}
