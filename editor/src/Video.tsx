import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Loop,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {loadFont as loadDevanagari} from '@remotion/google-fonts/NotoSansDevanagari';
import {loadFont as loadPoppins} from '@remotion/google-fonts/Poppins';
import type {ArthurScene, CatScene, Timeline} from './types';

const devanagari = loadDevanagari('normal', {weights: ['700'], subsets: ['devanagari', 'latin']});
const poppins = loadPoppins('normal', {weights: ['500', '700'], subsets: ['latin', 'latin-ext']});

const BLUE = '#1E6BFF';
const DEVANAGARI_FONT = `${devanagari.fontFamily}, sans-serif`;
const EN_FONT = `${poppins.fontFamily}, sans-serif`;
// fonte da legenda no idioma do vídeo (latim com acentos, ex.: romeno, ou devanagari, ex.: hindi)
const FontContext = React.createContext<string>(DEVANAGARI_FONT);

const fill: React.CSSProperties = {width: '100%', height: '100%', objectFit: 'cover'};

// ---------- Persistent Hook (faixa fixa no topo, vídeo inteiro) ----------
const Hook: React.FC<{text: string}> = ({text}) => (
  <div
    style={{
      position: 'absolute',
      top: 345,
      left: 0,
      right: 0,
      padding: '22px 60px',
      background: 'rgba(60,60,60,0.58)',
      color: '#fff',
      fontFamily: EN_FONT,
      fontWeight: 500,
      fontSize: 54,
      lineHeight: 1.25,
      textAlign: 'center',
    }}
  >
    {text}
  </div>
);

// ---------- Legenda (text overlay): hindi em cima, inglês estático embaixo ----------
const textShadow = '0 3px 10px rgba(0,0,0,0.75), 0 0 3px rgba(0,0,0,0.8)';

const Caption: React.FC<{words: {t: string; active: boolean}[] | string; en: string}> = ({words, en}) => {
  const mainFont = React.useContext(FontContext);
  return (
  <div
    style={{
      position: 'absolute',
      top: 1400,
      left: 40,
      right: 40,
      textAlign: 'center',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      gap: 26,
    }}
  >
    <div
      style={{
        fontFamily: mainFont,
        fontWeight: 700,
        fontSize: 62,
        lineHeight: 1.45,
        color: '#fff',
        textShadow,
      }}
    >
      {typeof words === 'string'
        ? words
        : words.map((w, i) => (
            <span
              key={i}
              style={{
                background: w.active ? BLUE : 'transparent',
                padding: '0 9px',
                borderRadius: 12,
                boxDecorationBreak: 'clone',
                WebkitBoxDecorationBreak: 'clone',
              }}
            >
              {w.t}{' '}
            </span>
          ))}
    </div>
    <div
      style={{
        fontFamily: EN_FONT,
        fontWeight: 500,
        fontSize: 40,
        lineHeight: 1.3,
        color: '#fff',
        textShadow,
        opacity: 0.95,
      }}
    >
      {en}
    </div>
  </div>
  );
};

// ---------- Cena do Arthur: vídeo + áudio originais, legenda palavra por palavra ----------
const ArthurSceneView: React.FC<{scene: ArthurScene}> = ({scene}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = scene.from + frame / fps;

  const line =
    [...scene.lines].reverse().find((l) => t >= l.start) ?? scene.lines[0];

  return (
    <AbsoluteFill>
      <OffthreadVideo src={staticFile('arthur.mp4')} startFrom={Math.round(scene.from * fps)} style={fill} />
      {line ? (
        <Caption
          en={line.en}
          words={line.words.map((w, i) => {
            const next = line.words[i + 1];
            const active = t >= w.s && (next ? t < next.s : true);
            return {t: w.t, active};
          })}
        />
      ) : null}
    </AbsoluteFill>
  );
};

// ---------- Cena do gato: vídeo mudo (continua de onde parou, em loop) + áudio da fala ----------
const CatSceneView: React.FC<{scene: CatScene; catFrames: number; showHook: boolean; hook: string}> = ({
  scene,
  catFrames,
  showHook,
  hook,
}) => {
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill>
      <Sequence from={-Math.round(scene.catOffset * fps)}>
        <Loop durationInFrames={catFrames}>
          <OffthreadVideo src={staticFile('cat.mp4')} muted style={fill} />
        </Loop>
      </Sequence>
      <Audio src={staticFile(scene.clip)} />
      {showHook ? <Hook text={hook} /> : null}
      <Caption words={scene.text} en={scene.en} />
    </AbsoluteFill>
  );
};

export const Main: React.FC<{timeline: Timeline}> = ({timeline}) => {
  const {fps} = timeline;
  const catFrames = Math.max(1, Math.round(timeline.catVideoDuration * fps));
  let cursor = 0;
  const scope = timeline.hookScope ?? 'all';
  const mainFont = timeline.font === 'latin' ? EN_FONT.replace('500', '700') : DEVANAGARI_FONT;

  return (
    <FontContext.Provider value={mainFont}>
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      {timeline.scenes.map((scene, i) => {
        const dur = Math.round((scene.type === 'arthur' ? scene.to - scene.from : scene.dur) * fps);
        const from = cursor;
        cursor += dur;
        return (
          <Sequence key={i} from={from} durationInFrames={dur}>
            {scene.type === 'arthur' ? (
              <ArthurSceneView scene={scene} />
            ) : (
              <CatSceneView
                scene={scene}
                catFrames={catFrames}
                showHook={scope === 'cat' && !!timeline.hook}
                hook={timeline.hook}
              />
            )}
          </Sequence>
        );
      })}
      {scope === 'all' && timeline.hook ? <Hook text={timeline.hook} /> : null}
    </AbsoluteFill>
    </FontContext.Provider>
  );
};
