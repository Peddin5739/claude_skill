import {
	AbsoluteFill,
	Audio,
	Easing,
	Img,
	interpolate,
	Loop,
	OffthreadVideo,
	Sequence,
	spring,
	staticFile,
	useCurrentFrame,
	useVideoConfig,
} from 'remotion';
import {Captions} from './Captions';
import {Effects} from './Effects';
import {fontFor, fontScale} from './fonts';
import {Camera, SceneProps, StoryProps} from './types';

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

const KenBurns: React.FC<{scene: SceneProps}> = ({scene}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const m = MOVES[scene.camera] ?? MOVES['zoom-in'];
	const p = interpolate(frame, [0, scene.durationInFrames], [0, 1], {
		easing: Easing.inOut(Easing.sin),
		extrapolateRight: 'clamp',
	});
	const lerp = (a: number, b: number) => a + (b - a) * p;
	// a gentle "breathing" drift so stills never look frozen
	const drift = Math.sin(frame / (fps * 2.2)) * 0.25;
	const transform = `scale(${lerp(m.s0, m.s1)}) translate(${lerp(m.x0, m.x1)}%, ${lerp(m.y0, m.y1)}%) rotate(${drift * 0.6}deg)`;

	if (scene.clip && scene.clipDuration > 0) {
		const sceneSec = scene.durationInFrames / fps;
		const rate = Math.min(1, Math.max(0.6, scene.clipDuration / sceneSec));
		const loopFrames = Math.max(1, Math.floor((scene.clipDuration / rate) * fps) - 1);
		return (
			<AbsoluteFill style={{transform: `scale(${1 + 0.06 * p})`}}>
				<Loop durationInFrames={loopFrames}>
					<OffthreadVideo
						src={staticFile(scene.clip)}
						muted
						playbackRate={rate}
						style={{width: '100%', height: '100%', objectFit: 'cover'}}
					/>
				</Loop>
			</AbsoluteFill>
		);
	}
	return (
		<AbsoluteFill style={{transform, willChange: 'transform'}}>
			<Img src={staticFile(scene.image)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
		</AbsoluteFill>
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

export const Scene: React.FC<{scene: SceneProps; index: number; story: StoryProps}> = ({scene, index, story}) => (
	<AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#000'}}>
		<KenBurns scene={scene} />
		<Effects effect={scene.effect} />
		{/* cinematic vignette + readability gradient for captions */}
		<AbsoluteFill
			style={{
				background:
					'radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,.55) 100%), ' +
					'linear-gradient(to bottom, rgba(0,0,0,.25) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 60%, rgba(0,0,0,.45) 100%)',
			}}
		/>
		{index === 0 ? <TitleOverlay story={story} sceneFrames={scene.durationInFrames} /> : null}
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
					position={index === 0 && scene.captionPosition === 'top' ? 'bottom' : scene.captionPosition}
				/>
			</Sequence>
		) : null}
	</AbsoluteFill>
);
