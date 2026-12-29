import {Fragment} from 'react';
import {AbsoluteFill, Audio, Easing, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {linearTiming, TransitionPresentation, TransitionSeries} from '@remotion/transitions';
import {fade} from '@remotion/transitions/fade';
import {flip} from '@remotion/transitions/flip';
import {slide} from '@remotion/transitions/slide';
import {wipe} from '@remotion/transitions/wipe';
import {MoralCard} from './MoralCard';
import {Scene} from './Scene';
import {StoryProps, TransitionName} from './types';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const presentation = (name: TransitionName, i: number): TransitionPresentation<any> => {
	const dir = i % 2 === 0 ? 'from-right' : 'from-left';
	if (name === 'slide') return slide({direction: dir});
	if (name === 'wipe') return wipe({direction: dir});
	if (name === 'flip') return flip({direction: dir});
	return fade();
};

export const Story: React.FC<StoryProps> = (props) => {
	const {fps, scenes, moral, music, musicVolume, totalFrames, look, blackFrom, musicFrom, fadeIn = 0, fadeOut = 0} = props;
	const frame = useCurrentFrame();
	return (
		<AbsoluteFill style={{backgroundColor: '#000'}}>
			<TransitionSeries>
				{scenes.map((sc, i) => (
					<Fragment key={sc.id}>
						<TransitionSeries.Sequence durationInFrames={sc.durationInFrames}>
							<Scene scene={sc} index={i} story={props} />
						</TransitionSeries.Sequence>
						{sc.transitionFrames > 0 ? (
							<TransitionSeries.Transition
								presentation={presentation(sc.transition, i)}
								timing={linearTiming({
									durationInFrames: sc.transitionFrames,
									easing: Easing.inOut(Easing.cubic),
								})}
							/>
						) : null}
					</Fragment>
				))}
				{moral.text ? (
					<TransitionSeries.Sequence durationInFrames={moral.durationInFrames}>
						<MoralCard moral={moral} story={props} />
					</TransitionSeries.Sequence>
				) : null}
			</TransitionSeries>
			{look === 'bright' ? (
				<AbsoluteFill
					style={{
						backgroundColor: '#141033',
						opacity: interpolate(frame, [totalFrames - 36, totalFrames - 4], [0, 1], {
							extrapolateLeft: 'clamp',
							extrapolateRight: 'clamp',
						}),
					}}
				/>
			) : null}
			{fadeIn || fadeOut ? (
				<AbsoluteFill
					style={{
						backgroundColor: '#000',
						opacity: Math.max(
							fadeIn ? interpolate(frame, [0, fadeIn], [1, 0], {extrapolateRight: 'clamp'}) : 0,
							fadeOut ? interpolate(frame, [totalFrames - fadeOut - 2, totalFrames - 2], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : 0,
						),
					}}
				/>
			) : null}
			{blackFrom && frame >= blackFrom ? <AbsoluteFill style={{backgroundColor: '#000'}} /> : null}
			{music ? (
				<Audio
					src={staticFile(music)}
					loop={musicFrom === undefined}
					trimBefore={musicFrom ? Math.round(musicFrom * fps) : undefined}
					volume={(f) =>
						musicFrom === undefined
							? interpolate(f, [0, 30, totalFrames - 45, totalFrames], [0, musicVolume, musicVolume, 0], {
									extrapolateLeft: 'clamp',
									extrapolateRight: 'clamp',
								})
							: musicVolume
					}
				/>
			) : null}
		</AbsoluteFill>
	);
};
