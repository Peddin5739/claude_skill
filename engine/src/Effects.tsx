import {AbsoluteFill, random, useCurrentFrame, useVideoConfig} from 'remotion';
import {Effect} from './types';

type P = {x: number; y: number; size: number; speed: number; phase: number; hue: number};

const particles = (seed: string, n: number): P[] =>
	Array.from({length: n}, (_, i) => ({
		x: random(`${seed}-x-${i}`),
		y: random(`${seed}-y-${i}`),
		size: random(`${seed}-s-${i}`),
		speed: random(`${seed}-v-${i}`),
		phase: random(`${seed}-p-${i}`) * Math.PI * 2,
		hue: random(`${seed}-h-${i}`),
	}));

const wrap = (v: number, max: number) => ((v % max) + max) % max;

const Fireflies: React.FC = () => {
	const f = useCurrentFrame();
	const {width: W, height: H} = useVideoConfig();
	return (
		<AbsoluteFill style={{mixBlendMode: 'screen'}}>
			{particles('ff', 30).map((p, i) => {
				const s = 6 + p.size * 10;
				const x = p.x * W + Math.sin(f / 45 + p.phase) * 50;
				const y = wrap(p.y * H - f * (0.3 + p.speed * 0.6) + Math.cos(f / 60 + p.phase) * 30, H);
				const o = 0.35 + 0.65 * Math.abs(Math.sin(f / (10 + p.speed * 12) + p.phase));
				return (
					<div
						key={i}
						style={{
							position: 'absolute', left: x, top: y, width: s, height: s, borderRadius: '50%', opacity: o,
							background: '#fff9c4', boxShadow: `0 0 ${s * 2}px ${s}px rgba(214,255,120,.55)`,
						}}
					/>
				);
			})}
		</AbsoluteFill>
	);
};

const Petals: React.FC = () => {
	const f = useCurrentFrame();
	const {width: W, height: H} = useVideoConfig();
	const colors = ['#ff9f1c', '#ffbf00', '#ff6b35', '#e63946', '#ffd166'];
	return (
		<AbsoluteFill>
			{particles('pt', 26).map((p, i) => {
				const s = 14 + p.size * 18;
				const y = wrap(p.y * H + f * (2 + p.speed * 3), H + 80) - 40;
				const x = p.x * W + Math.sin(f / 28 + p.phase) * 60;
				return (
					<div
						key={i}
						style={{
							position: 'absolute', left: x, top: y, width: s, height: s * 0.6, opacity: 0.9,
							background: colors[i % colors.length], borderRadius: '60% 0 60% 0',
							transform: `rotate(${f * (2 + p.speed * 4) + p.phase * 57}deg) rotateX(${f * 3}deg)`,
							boxShadow: 'inset -2px -2px 4px rgba(0,0,0,.2)',
						}}
					/>
				);
			})}
		</AbsoluteFill>
	);
};

const Dust: React.FC<{seed?: string; color?: string; rise?: number; n?: number}> = ({
	seed = 'du', color = 'rgba(255,236,179,.9)', rise = 0.35, n = 45,
}) => {
	const f = useCurrentFrame();
	const {width: W, height: H} = useVideoConfig();
	return (
		<AbsoluteFill style={{mixBlendMode: 'screen'}}>
			{particles(seed, n).map((p, i) => {
				const s = 2 + p.size * 5;
				const y = wrap(p.y * H - f * rise * (0.5 + p.speed), H);
				const x = p.x * W + Math.sin(f / 70 + p.phase) * 25;
				return (
					<div
						key={i}
						style={{
							position: 'absolute', left: x, top: y, width: s, height: s, borderRadius: '50%',
							background: color, opacity: 0.25 + 0.5 * Math.abs(Math.sin(f / 30 + p.phase)),
							boxShadow: `0 0 ${s * 2}px ${color}`,
						}}
					/>
				);
			})}
		</AbsoluteFill>
	);
};

const Rain: React.FC = () => {
	const f = useCurrentFrame();
	const {width: W, height: H} = useVideoConfig();
	return (
		<AbsoluteFill>
			<AbsoluteFill style={{background: 'rgba(30,50,80,.28)'}} />
			{particles('rn', 110).map((p, i) => {
				const len = 40 + p.size * 60;
				const y = wrap(p.y * H + f * (28 + p.speed * 18), H + len) - len;
				const x = wrap(p.x * W - f * 4, W);
				return (
					<div
						key={i}
						style={{
							position: 'absolute', left: x, top: y, width: 2, height: len, opacity: 0.35 + p.hue * 0.3,
							background: 'linear-gradient(to bottom, rgba(255,255,255,0), rgba(220,235,255,.9))',
							transform: 'rotate(10deg)',
						}}
					/>
				);
			})}
		</AbsoluteFill>
	);
};

const Mist: React.FC = () => {
	const f = useCurrentFrame();
	const {width: W, height: H} = useVideoConfig();
	return (
		<AbsoluteFill>
			{particles('mi', 6).map((p, i) => {
				const s = Math.max(W, H) * (0.5 + p.size * 0.4);
				const x = wrap(p.x * W + f * (0.4 + p.speed * 0.8), W + s) - s / 2;
				const y = H * (0.35 + p.y * 0.6) - s / 2;
				return (
					<div
						key={i}
						style={{
							position: 'absolute', left: x - s / 2, top: y, width: s, height: s * 0.5, opacity: 0.3,
							background: 'radial-gradient(ellipse at center, rgba(235,240,245,.85) 0%, rgba(235,240,245,0) 70%)',
						}}
					/>
				);
			})}
		</AbsoluteFill>
	);
};

const Diya: React.FC = () => {
	const f = useCurrentFrame();
	const flicker = 0.38 + 0.08 * Math.sin(f / 3.1) + 0.05 * Math.sin(f / 1.7 + 1);
	return (
		<AbsoluteFill>
			<AbsoluteFill
				style={{
					opacity: flicker, mixBlendMode: 'screen',
					background: 'radial-gradient(ellipse at 50% 100%, rgba(255,170,60,.95) 0%, rgba(255,120,20,.35) 35%, rgba(0,0,0,0) 70%)',
				}}
			/>
			<Dust seed="dy" color="rgba(255,190,90,.95)" rise={1.2} n={18} />
		</AbsoluteFill>
	);
};

const Divine: React.FC = () => {
	const f = useCurrentFrame();
	const pulse = 0.55 + 0.15 * Math.sin(f / 20);
	return (
		<AbsoluteFill style={{mixBlendMode: 'screen'}}>
			<AbsoluteFill
				style={{
					opacity: pulse * 0.55,
					transform: `rotate(${f * 0.15}deg) scale(2.2)`,
					background:
						'repeating-conic-gradient(from 0deg at 50% 32%, rgba(255,223,128,.55) 0deg 4deg, rgba(255,223,128,0) 4deg 14deg)',
					maskImage: 'radial-gradient(circle at 50% 32%, black 0%, transparent 45%)',
					WebkitMaskImage: 'radial-gradient(circle at 50% 32%, black 0%, transparent 45%)',
				}}
			/>
			<AbsoluteFill
				style={{
					opacity: pulse,
					background: 'radial-gradient(circle at 50% 32%, rgba(255,240,200,.75) 0%, rgba(255,200,90,.25) 22%, rgba(0,0,0,0) 50%)',
				}}
			/>
			<Dust seed="dv" color="rgba(255,240,190,.95)" rise={0.6} n={30} />
		</AbsoluteFill>
	);
};

const Embers: React.FC = () => (
	<AbsoluteFill>
		<AbsoluteFill style={{background: 'linear-gradient(to top, rgba(255,80,0,.28), rgba(0,0,0,0) 55%)', mixBlendMode: 'screen'}} />
		<Dust seed="em" color="rgba(255,120,40,.95)" rise={2.4} n={40} />
	</AbsoluteFill>
);

const Water: React.FC = () => {
	const f = useCurrentFrame();
	return (
		<AbsoluteFill style={{mixBlendMode: 'overlay', opacity: 0.45}}>
			<AbsoluteFill
				style={{
					top: '55%',
					background: `repeating-linear-gradient(${178 + Math.sin(f / 40) * 2}deg, rgba(255,255,255,0) 0px, rgba(255,255,255,.55) ${6 + Math.sin(f / 9) * 3}px, rgba(255,255,255,0) 18px)`,
					backgroundPositionY: f * 1.5,
					maskImage: 'linear-gradient(to bottom, transparent, black 30%)',
					WebkitMaskImage: 'linear-gradient(to bottom, transparent, black 30%)',
				}}
			/>
		</AbsoluteFill>
	);
};

export const Effects: React.FC<{effect: Effect}> = ({effect}) => {
	switch (effect) {
		case 'fireflies': return <Fireflies />;
		case 'petals': return <Petals />;
		case 'dust': return <Dust />;
		case 'rain': return <Rain />;
		case 'mist':
		case 'smoke': return <Mist />; // with a depth map Living.tsx draws these instead
		case 'light': return <Dust />;
		case 'diya': return <Diya />;
		case 'divine': return <Divine />;
		case 'embers': return <Embers />;
		case 'water': return <Water />;
		default: return null;
	}
};
