import {AbsoluteFill, Audio, Img, interpolate, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Effects} from './Effects';
import {fontFor, fontScale} from './fonts';
import {MoralProps, StoryProps} from './types';

export const MoralCard: React.FC<{moral: MoralProps; story: StoryProps}> = ({moral, story}) => {
	const frame = useCurrentFrame();
	const {fps, width} = useVideoConfig();
	const portrait = story.format === 'portrait';
	const t = (frame - moral.audioStartFrame) / fps;
	const labelIn = spring({frame: frame - 4, fps, config: {damping: 13}});
	const textIn = spring({frame: frame - moral.audioStartFrame + 6, fps, config: {damping: 16}});
	const zoom = interpolate(frame, [0, moral.durationInFrames], [1.12, 1.22]);
	const size = (portrait ? width * 0.07 : width * 0.04) * fontScale(story.lang);
	const lineW = interpolate(labelIn, [0, 1], [0, portrait ? 360 : 480]);

	// karaoke over the moral sentence: highlight up to the word being spoken
	const spokenChars = moral.words.filter((w) => t >= w.start).reduce((n, w) => n + w.text.length, 0);
	const totalChars = moral.words.reduce((n, w) => n + w.text.length, 0) || 1;
	const progress = Math.min(1, spokenChars / totalChars);
	const textWords = moral.text.split(/\s+/);
	const showText = story.captions;

	return (
		<AbsoluteFill style={{backgroundColor: moral.image ? '#120a04' : '#000', overflow: 'hidden'}}>
			{moral.image ? (
				<AbsoluteFill
					style={{
						transform: `scale(${zoom})`,
						filter: showText ? 'blur(14px) brightness(.45) saturate(1.2)' : 'brightness(.8) saturate(1.1)',
					}}
				>
					<Img src={staticFile(moral.image)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
				</AbsoluteFill>
			) : null}
			{/* no image = plain black ending (story.json endCard: "black"), so no petals either */}
			{moral.image ? <Effects effect="petals" /> : null}
			{showText ? (
			<AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', padding: '0 9%', textAlign: 'center'}}>
				<div
					style={{
						fontFamily: fontFor(story.lang),
						fontWeight: 800,
						fontSize: size * 0.9,
						color: story.accent,
						letterSpacing: story.lang === 'en' ? 6 : 0,
						textTransform: 'uppercase',
						opacity: labelIn,
						transform: `translateY(${(1 - labelIn) * 30}px)`,
						textShadow: '0 0 20px rgba(0,0,0,.8)',
					}}
				>
					{moral.label}
				</div>
				<div style={{height: 4, width: lineW, margin: `${size * 0.3}px 0 ${size * 0.5}px`, borderRadius: 2,
					background: `linear-gradient(90deg, transparent, ${story.accent}, transparent)`}} />
				<div
					style={{
						fontFamily: fontFor(story.lang),
						fontWeight: 700,
						fontSize: size,
						lineHeight: 1.4,
						opacity: textIn,
						transform: `scale(${0.9 + 0.1 * textIn})`,
						color: '#fff',
						textShadow: '0 0 8px rgba(0,0,0,.95), 0 3px 4px rgba(0,0,0,.8)',
					}}
				>
					{textWords.map((w, i) => (
						<span key={i} style={{opacity: (i + 0.5) / textWords.length <= progress ? 1 : 0.5}}>
							{w}{' '}
						</span>
					))}
				</div>
			</AbsoluteFill>
			) : null}
			{moral.audio ? (
				<Sequence from={moral.audioStartFrame} layout="none">
					<Audio src={staticFile(moral.audio)} />
				</Sequence>
			) : null}
		</AbsoluteFill>
	);
};
