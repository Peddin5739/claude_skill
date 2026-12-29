export type Lang = 'en' | 'hi' | 'te' | 'ta';
export type Format = 'portrait' | 'landscape';
export type Camera =
	| 'zoom-in'
	| 'zoom-out'
	| 'pan-left'
	| 'pan-right'
	| 'pan-up'
	| 'pan-down'
	| 'push-in-left'
	| 'push-in-right'
	| 'static';
export type Effect =
	| 'none'
	| 'fireflies'
	| 'petals'
	| 'dust'
	| 'rain'
	| 'mist'
	| 'diya'
	| 'divine'
	| 'embers'
	| 'water'
	| 'smoke'
	| 'light';
export type TransitionName = 'fade' | 'slide' | 'wipe' | 'flip' | 'none';
export type CaptionPosition = 'bottom' | 'middle' | 'top';

/** Word timing in seconds, relative to the start of the narration clip. */
export type Word = {text: string; start: number; end: number};

/** One camera shot inside a scene: an AI video clip, or a still animated with a camera move. */
export type ShotProps = {
	id: string;
	image: string;
	clip: string | null;
	/** seconds of the clip that are left after clipFrom */
	clipDuration: number;
	/** seconds skipped at the start of the clip */
	clipFrom?: number;
	durationInFrames: number;
	/** part of the picture that fills the frame: centre in % and zoom (1 = the whole picture) */
	view?: View | null;
	/** camera move of this shot; empty = the scene's */
	camera?: Camera | null;
	/** grey map, white = near: the picture is drawn with depth (Living.tsx) */
	depth?: string | null;
	/** depth (0-1) that stays put while the camera moves */
	focus?: number;
};

export type View = {x: number; y: number; zoom: number};

/** On-screen text of one scene. "note" = handwriting for letters and paper notes. Lines split on \n. */
export type ScreenText = {
	text: string;
	style: 'bold' | 'note';
	position: CaptionPosition;
	/** seconds after the scene starts */
	at: number;
	/** notes: centre of the text in % of the picture, and tilt in degrees, to sit on the paper */
	x: number;
	y: number;
	rotate: number;
	/** 1 = normal size, 2 = twice as big */
	size?: number;
	/** the words as a finished transparent picture, as large as the video (titles.py); text is then not drawn */
	image?: string | null;
	/** seconds after the scene starts when the text is gone; empty = stays */
	until?: number;
};

export type SceneProps = {
	id: string;
	shots: ShotProps[];
	camera: Camera;
	effect: Effect;
	transition: TransitionName;
	transitionFrames: number;
	captionPosition: CaptionPosition;
	durationInFrames: number;
	audio: string;
	audioStartFrame: number;
	words: Word[];
	/** words drawn on the picture (always shown, unlike captions); null = none */
	screenText: ScreenText | null;
};

export type MoralProps = {
	label: string;
	text: string;
	audio: string;
	image: string | null;
	audioStartFrame: number;
	durationInFrames: number;
	words: Word[];
};

export type StoryProps = {
	format: Format;
	lang: Lang;
	fps: number;
	accent: string;
	title: string;
	source: string;
	captions: boolean;
	/** "bright" = no dark vignette, warm rounded sing-along captions (kids songs) */
	look?: 'bright';
	/** frame of a smash-cut to black */
	blackFrom?: number;
	music: string | null;
	musicVolume: number;
	/** seconds of the music file skipped at the start: one long track under a video made of chapters */
	musicFrom?: number;
	/** this file is chapter 2, 3, ...: no title on its first scene */
	laterChapter?: boolean;
	/** frames of black at the start and end of a chapter */
	fadeIn?: number;
	fadeOut?: number;
	scenes: SceneProps[];
	moral: MoralProps;
	totalFrames: number;
};

export const SIZES: Record<Format, {width: number; height: number}> = {
	portrait: {width: 1080, height: 1920},
	landscape: {width: 1920, height: 1080},
};
