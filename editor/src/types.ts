export type Word = {t: string; s: number; e: number};

export type ArthurLine = {
  words: Word[];
  en: string;
  start: number; // segundos no vídeo do Arthur
  end: number;
};

export type ArthurScene = {
  type: 'arthur';
  from: number; // segundos no vídeo do Arthur
  to: number;
  lines: ArthurLine[];
};

export type CatScene = {
  type: 'cat';
  clip: string; // arquivo de áudio em public/
  dur: number; // segundos
  catOffset: number; // de onde o vídeo do gato continua (segundos)
  text: string;
  en: string;
};

export type Scene = ArthurScene | CatScene;

export type Timeline = {
  fps: number;
  width: number;
  height: number;
  hook: string;
  hookScope?: 'all' | 'cat'; // 'cat' = o vídeo do Arthur já traz o hook; desenha só nas cenas do gato
  font?: 'devanagari' | 'latin';
  catVideoDuration: number;
  scenes: Scene[];
};
