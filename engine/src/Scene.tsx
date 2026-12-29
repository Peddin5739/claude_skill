import {
	AbsoluteFill,
	Audio,
	Easing,
	Freeze,
	Img,
	interpolate,
	OffthreadVideo,
	Sequence,
	spring,
	staticFile,
	useCurrentFrame,
	useVideoConfig,
} from 'remotion';
import {Captions} from './Captions';
import {Effects} from './Effects';
import {fontFor, fontScale, noteFont} from './fonts';
import {Living, LIVING_EFFECTS} from './Living';
import {Camera, Effect, Lang, SceneProps, ScreenText, ShotProps, StoryProps} from './types';

type Move = {s0: number; s1: number; x0: number; x1: number; y0: number; y1: number};

const MOVES: Record<Camera, Move> = {
	'zoom-in': {s0: 1.0, s1: 1.18, x0: 0, x1: 0, y0: 0, y1: 0},
	'zoom-out': {s0: 1.18, s1: 1.0, x0: 0, x1: 0, y0: 0, y1: 0},
	'pan-left': {s0: 1.15, s1: 1.15, x0: 5, x1: -5, y0: 0, y1: 0},
	'pan-right': {s0: 1.15, s1: 1.15, x0: -5, x1: 5, y0: 0, y1: 0},
	'pan-up': {s0: 1.15, s1: 1.15, x0: 0, x1: 0, y0: -5, y1: 5},
	'pan-down': {s0: 1.15, s1: 1.15, x0: 0, x1: 0, y0: 5, y1: -5},
	'push-in-left': {s0: 1.05, s1: 1.22, x0: 0, x1: -4, y0: 0, y1: 0},
	'push-in-right': {s0: 1.05, s1: 1.22, x0: 0, x1: 4, y0: 0, y1: 0},
	static: {s0: 1.04, s1: 1.07, x0: 0, x1: 0, y0: 0, y1: 0},
};

const ShotView: React.FC<{shot: ShotProps; camera: Camera; effect: Effect; seed: number}> = ({shot, camera, effect, seed}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const m = MOVES[camera] ?? MOVES['zoom-in'];
	const p = interpolate(frame, [0, shot.durationInFrames], [0, 1], {
		easing: Easing.inOut(Easing.sin),
		extrapolateRight: 'clamp',
	});
	const lerp = (a: number, b: number) => a + (b - a) * p;
	// a gentle "breathing" drift so stills never look frozen
	const drift = Math.sin(frame / (fps * 2.2)) * 0.25;
	const transform = `scale(${lerp(m.s0, m.s1)}) translate(${lerp(m.x0, m.x1)}%, ${lerp(m.y0, m.y1)}%) rotate(${drift * 0.6}deg)`;

	if (shot.clip && shot.clipDuration > 0) {
		// real speed (at most 12% slower), never looped; if a clip is still short, hold its last frame
		const shotSec = shot.durationInFrames / fps;
		const rate = Math.min(1, Math.max(0.88, shot.clipDuration / shotSec));
		const playFrames = Math.floor(((shot.clipDuration - 0.1) / rate) * fps);
		const video = (
			<OffthreadVideo
				src={staticFile(shot.clip)}
				muted
				trimBefore={Math.round((shot.clipFrom ?? 0) * fps)}
				playbackRate={rate}
				style={{width: '100%', height: '100%', objectFit: 'cover'}}
			/>
		);
		return (
			<AbsoluteFill>
				{frame < playFrames ? video : <Freeze frame={playFrames - 1}>{video}</Freeze>}
			</AbsoluteFill>
		);
	}
	if (shot.depth) {
		return (
			<AbsoluteFill>
				<Living shot={shot} camera={camera} effect={effect} seed={seed} />
			</AbsoluteFill>
		);
	}
	// a view: the part around (x, y) fills the frame
	const z = Math.max(1, shot.view?.zoom ?? 1);
	const off = (c: number) => Math.max(-50 * (z - 1), Math.min(50 * (z - 1), (50 - c) * z));
	return (
		<AbsoluteFill style={{transform, willChange: 'transform'}}>
			<AbsoluteFill style={z > 1 ? {transform: `translate(${off(shot.view?.x ?? 50)}%, ${off(shot.view?.y ?? 50)}%) scale(${z})`} : undefined}>
				<Img src={staticFile(shot.image)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
			</AbsoluteFill>
		</AbsoluteFill>
	);
};

// later shots in a scene vary the camera so consecutive stills never repeat the same move
const ALT_CAMERAS: Camera[] = ['push-in-right', 'zoom-out', 'push-in-left', 'zoom-in'];

const Shots: React.FC<{scene: SceneProps; index: number}> = ({scene, index}) => {
	const starts = scene.shots.map((_, k) =>
		scene.shots.slice(0, k).reduce((sum, s) => sum + s.durationInFrames, 0),
	);
	return (
		<>
			{scene.shots.map((shot, k) => {
				const last = k === scene.shots.length - 1;
				const camera = shot.camera ?? (k === 0 ? scene.camera : ALT_CAMERAS[(k - 1) % ALT_CAMERAS.length]);
				return (
					<Sequence
						key={shot.id}
						from={starts[k]}
						durationInFrames={last ? undefined : shot.durationInFrames}
					>
						<ShotView shot={shot} camera={camera} effect={scene.effect} seed={index * 5 + k} />
					</Sequence>
				);
			})}
		</>
	);
};

const TitleOverlay: React.FC<{story: StoryProps; sceneFrames: number}> = ({story, sceneFrames}) => {
	const frame = useCurrentFrame();
	const {fps, width} = useVideoConfig();
	const portrait = story.format === 'portrait';
	const end = Math.min(sceneFrames - 10, Math.round(fps * 3.2));
	const enter = spring({frame, fps, config: {damping: 14, stiffness: 120}});
	const exit = interpolate(frame, [end - 12, end], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
	const size = (portrait ? width * 0.075 : width * 0.042) * fontScale(story.lang);
	return (
		<AbsoluteFill
			style={{
				justifyContent: 'flex-start',
				alignItems: 'center',
				paddingTop: portrait ? '12%' : '5%',
				opacity: exit,
			}}
		>
			<div
				style={{
					transform: `translateY(${(1 - enter) * -60}px) scale(${0.85 + 0.15 * enter})`,
					opacity: enter,
					textAlign: 'center',
					padding: '0 6%',
				}}
			>
				<div
					style={{
						fontFamily: fontFor(story.lang),
						fontWeight: 800,
						fontSize: size,
						lineHeight: 1.25,
						color: '#fff',
						textShadow: `0 0 24px rgba(0,0,0,.85), 0 4px 0 ${story.accent}`,
					}}
				>
					{story.title}
				</div>
				{story.source ? (
					<div
						style={{
							marginTop: size * 0.25,
							fontFamily: fontFor('en'),
							fontWeight: 600,
							fontSize: size * 0.42,
							color: story.accent,
							letterSpacing: 2,
							textTransform: 'uppercase',
							textShadow: '0 0 12px rgba(0,0,0,.9)',
						}}
					>
						{story.source}
					</div>
				) : null}
			</div>
		</AbsoluteFill>
	);
};

const TextOverlay: React.FC<{item: ScreenText; lang: Lang; accent: string}> = ({item, lang, accent}) => {
	const frame = useCurrentFrame();
	const {fps, width, height} = useVideoConfig();
	const enter = spring({frame: frame - Math.round(item.at * fps), fps, config: {damping: 14, stiffness: 130}});
	const gone = item.until ? interpolate(frame, [item.until * fps - 6, item.until * fps], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : 1;
	if (item.image) {
		const t = frame / fps - item.at; // golden letters rise slowly out of the picture
		const show = interpolate(t, [0, 0.9], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
		return (
			<AbsoluteFill style={{opacity: show * gone, transform: `scale(${0.96 + 0.04 * show + 0.004 * Math.max(t, 0)})`}}>
				<Img src={staticFile(item.image)} style={{width: '100%', height: '100%'}} />
			</AbsoluteFill>
		);
	}
	const note = item.style === 'note';
	const lines = item.text.split('\n');
	const size = Math.min(width, height) * (note ? 0.074 : 0.062) * fontScale(lang) * (item.size ?? 1);
	return (
		<AbsoluteFill
			style={{
				justifyContent: note ? 'center' : {top: 'flex-start', middle: 'center', bottom: 'flex-end'}[item.position],
				top: note || item.position === 'middle' ? `${item.y - 50}%` : 0,
				left: `${item.x - 50}%`,
				alignItems: 'center',
				padding: note ? (width > height ? '0' : '0 12%') : width > height ? '4% 6% 5%' : '16% 6% 24%',
			}}
		>
			<div
				style={{
					opacity: enter * gone,
					transform: note ? `rotate(${item.rotate}deg)` : `scale(${0.8 + 0.2 * enter})`,
					textAlign: 'center',
					whiteSpace: 'pre-wrap',
					lineHeight: 1.15,
					fontSize: size,
					fontWeight: note ? 700 : 800,
					fontFamily: note ? `${noteFont}, ${fontFor(lang)}` : fontFor(lang),
					color: note ? '#26304f' : '#fff',
					WebkitTextStroke: note ? undefined : `${size * 0.16}px #000`,
					paintOrder: 'stroke fill',
				}}
			>
				{lines.map((line, i) => (
					<div key={i} style={!note && i === 0 && lines.length > 1 ? {color: accent, fontSize: size * 1.35} : undefined}>
						{line}
					</div>
				))}
			</div>
		</AbsoluteFill>
	);
};

export const Scene: React.FC<{scene: SceneProps; index: number; story: StoryProps}> = ({scene, index, story}) => (
	<AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#000'}}>
		<Shots scene={scene} index={index} />
		{/* pictures with depth draw mist, smoke, rain and light themselves */}
		{LIVING_EFFECTS.includes(scene.effect) && scene.shots.some((s) => s.depth) ? null : <Effects effect={scene.effect} />}
		{/* cinematic vignette + readability gradient for captions */}
		{story.look === 'bright' ? null : <AbsoluteFill
			style={{
				background:
					'radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,.55) 100%), ' +
					'linear-gradient(to bottom, rgba(0,0,0,.25) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 60%, rgba(0,0,0,.45) 100%)',
			}}
		/>}
		{index === 0 && story.captions && !story.laterChapter ? <TitleOverlay story={story} sceneFrames={scene.durationInFrames} /> : null}
		{scene.screenText ? <TextOverlay item={scene.screenText} lang={story.lang} accent={story.accent} /> : null}
		<Sequence from={scene.audioStartFrame} layout="none">
			<Audio src={staticFile(scene.audio)} />
		</Sequence>
		{story.captions ? (
			<Sequence from={scene.audioStartFrame}>
				<Captions
					words={scene.words}
					lang={story.lang}
					format={story.format}
					accent={story.accent}
					look={story.look}
					position={index === 0 && scene.captionPosition === 'top' ? 'bottom' : scene.captionPosition}
				/>
			</Sequence>
		) : null}
	</AbsoluteFill>
);
