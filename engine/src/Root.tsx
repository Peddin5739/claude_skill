import {Composition} from 'remotion';
import {Story} from './Story';
import {SIZES, StoryProps} from './types';

const defaultProps: StoryProps = {
	format: 'portrait',
	lang: 'en',
	fps: 30,
	accent: '#FF9933',
	title: 'Run: python pipeline/render.py stories/<slug> --preview',
	source: '',
	captions: true,
	music: null,
	musicVolume: 0.12,
	scenes: [],
	moral: {label: 'Moral', text: '', audio: '', image: '', audioStartFrame: 0, durationInFrames: 60, words: []},
	totalFrames: 60,
};

export const RemotionRoot: React.FC = () => (
	<Composition
		id="Story"
		component={Story}
		defaultProps={defaultProps}
		durationInFrames={60}
		fps={30}
		width={1080}
		height={1920}
		calculateMetadata={({props}) => ({
			durationInFrames: Math.max(1, props.totalFrames),
			fps: props.fps,
			...SIZES[props.format],
		})}
	/>
);
