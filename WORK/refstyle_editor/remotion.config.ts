import { Config } from '@remotion/cli/config';

// Plain CPU rendering: nothing in this editor needs WebGL.
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(92);
Config.setConcurrency(6);
Config.setDelayRenderTimeoutInMilliseconds(120000);
