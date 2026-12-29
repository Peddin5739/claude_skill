import {useEffect, useLayoutEffect, useRef, useState} from 'react';
import {cancelRender, continueRender, delayRender, Easing, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Camera, Effect, ShotProps} from './types';

/**
 * A still picture with real depth. The depth map says how near every point is; a virtual camera travels a little and near
 * things move more than far ones. Mist, smoke, rain and light are drawn at their own depth, so people stand in front of them.
 */

/** effects drawn here instead of as a flat layer in Effects.tsx */
export const LIVING_EFFECTS: Effect[] = ['mist', 'smoke', 'rain', 'light'];

// start and end of: picture scale, dolly (near things grow more), sideways travel, up/down travel
type Path = {s: [number, number]; z: [number, number]; x: [number, number]; y: [number, number]};
const PATHS: Record<Camera, Path> = {
	'zoom-in': {s: [1.04, 1.17], z: [-0.05, 0.14], x: [-0.15, 0.15], y: [0, 0]},
	'zoom-out': {s: [1.18, 1.05], z: [0.14, -0.05], x: [0.15, -0.15], y: [0, 0]},
	'pan-left': {s: [1.13, 1.15], z: [0, 0.04], x: [1.4, -1.4], y: [0, 0]},
	'pan-right': {s: [1.13, 1.15], z: [0, 0.04], x: [-1.4, 1.4], y: [0, 0]},
	'pan-up': {s: [1.13, 1.15], z: [0, 0.04], x: [0, 0], y: [1.4, -1.4]},
	'pan-down': {s: [1.13, 1.15], z: [0, 0.04], x: [0, 0], y: [-1.4, 1.4]},
	'push-in-left': {s: [1.05, 1.17], z: [-0.04, 0.12], x: [0.7, -0.9], y: [0, 0]},
	'push-in-right': {s: [1.05, 1.17], z: [-0.04, 0.12], x: [-0.7, 0.9], y: [0, 0]},
	static: {s: [1.06, 1.08], z: [0, 0.03], x: [-0.4, 0.4], y: [0, 0]},
};

const VERT = 'attribute vec2 p; varying vec2 q; void main(){ q = vec2(p.x, -p.y) * .5; gl_Position = vec4(p, 0., 1.); }';

const FRAG = `
precision highp float;
varying vec2 q;                 // -.5 to .5, y down
uniform sampler2D pic, map;
uniform vec2 centre, window;    // part of the picture that fills the frame
uniform vec2 texel;             // one point of the depth map
uniform vec2 travel;            // sideways travel of near things, in picture widths/heights
uniform float dolly, focus, t, aspect, strength;
uniform int effect;             // 0 none, 1 mist, 2 smoke, 3 rain, 4 light

vec2 at(float d) {
	float k = d - focus;
	return clamp(centre + q * window / (1. + dolly * k) + travel * k, .001, .999);
}
float near(vec2 u) { return texture2D(map, u).r; }
// the map is a little wider than the people (their edges move with them); mist, rain and light need the true edge
float inner(vec2 u) {
	vec2 r = texel * 3., s = r * .7;
	float a = min(min(near(u + vec2(r.x, 0.)), near(u - vec2(r.x, 0.))), min(near(u + vec2(0., r.y)), near(u - vec2(0., r.y))));
	float b = min(min(near(u + s), near(u - s)), min(near(u + vec2(s.x, -s.y)), near(u + vec2(-s.x, s.y))));
	return min(near(u), min(a, b));
}
float hash(vec2 p) { p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float cloud(vec2 p) { return .55 * noise(p) + .3 * noise(p * 2.1 + 7.3) + .15 * noise(p * 4.3 + 1.7); }
float drops(vec2 p, float cells, float speed, float len) {
	p.x += p.y * .12;
	vec2 g = vec2(p.x * cells, p.y * cells / len);
	float col = floor(g.x), r = hash(vec2(col, 3.1));
	g.y -= t * speed * (.8 + .4 * r) + r * 17.;
	float on = step(.55, hash(vec2(col, floor(g.y)))), y = fract(g.y);
	return on * smoothstep(.5, .1, abs(fract(g.x) - .5) * 7.) * smoothstep(0., .5, y) * smoothstep(1., .8, y);
}
void main() {
	// walk from near to far until the line of sight meets the surface
	float d = 1., hit = 0., last = 1., gap = 0.;
	for (int i = 0; i < 9; i++) {
		float here = near(at(d));
		if (here >= d) { float over = here - d; hit = mix(d, last, over / max(over + gap, 1e-4)); break; }
		gap = d - here; last = d; d -= .125;
	}
	vec2 u = at(hit);
	vec3 c = texture2D(pic, u).rgb;
	float n = effect == 0 ? 0. : inner(u);
	vec2 w = vec2(q.x * aspect, q.y);
	float behind = 1. - .88 * smoothstep(focus - .16, focus + .04, n); // people the camera looks at stay clear
	if (effect == 1) {
		float m = cloud(w * vec2(1.6, 3.2) + vec2(t * .10, t * .015)) * cloud(w * vec2(2.7, 4.6) - vec2(t * .07, 0.) + 5.);
		float low = smoothstep(-.35, .45, q.y);
		c = mix(c, vec3(.80, .85, .92) * (.35 + .75 * dot(c, vec3(.33)) + .25), clamp(m * 1.7 * low * behind * strength, 0., .6));
	} else if (effect == 2) {
		float bend = noise(vec2(w.y * 2. + t * .3, t * .1)) - .5;
		float m = cloud(vec2(w.x * 3.2 + bend * .7, w.y * 2.2 + t * .28)) * cloud(vec2(w.x * 5.1 - bend, w.y * 3.4 + t * .42) + 9.);
		c = mix(c, vec3(.62, .60, .60) * (.4 + dot(c, vec3(.4))), clamp((m - .12) * 2.1 * behind * strength, 0., .55));
	} else if (effect == 3) {
		float far = drops(w, 95., 5., 7.) * (1. - smoothstep(.1, .45, n)) * .22 + drops(w + 3.7, 55., 4.2, 7.) * (1. - smoothstep(.35, .8, n)) * .26;
		c = c * vec3(.86, .92, 1.) + vec3(.75, .84, .95) * (far + drops(w + 8.1, 24., 3.2, 8.) * .20) * strength;
	} else if (effect == 4) {
		vec2 s = vec2(q.x * aspect + .95, q.y + .75);
		float a = atan(s.y, s.x), r = length(s);
		float ray = smoothstep(.42, .8, noise(vec2(a * 13. + t * .10, 1.3))) * .7 + smoothstep(.5, .9, noise(vec2(a * 29. - t * .13, 8.))) * .4;
		float dust = smoothstep(.93, 1., noise(w * 42. + vec2(t * .35, -t * .22))) * .5;
		c += vec3(1., .86, .60) * (ray * (1. - .55 * n) * smoothstep(1.9, .3, r) * .30 + dust * ray * .5) * strength * (.94 + .06 * sin(t * 1.3));
	}
	gl_FragColor = vec4(c, 1.);
}`;

const load = (src: string) =>
	new Promise<HTMLImageElement>((ok, no) => {
		const im = new Image();
		im.onload = () => ok(im);
		im.onerror = () => no(new Error(`cannot load ${src}`));
		im.src = src;
	});

type Scene = {gl: WebGLRenderingContext; at: (name: string) => WebGLUniformLocation | null; aspect: number};

const start = (canvas: HTMLCanvasElement, pic: HTMLImageElement, map: HTMLImageElement): Scene => {
	const gl = canvas.getContext('webgl', {preserveDrawingBuffer: true, antialias: false, alpha: false});
	if (!gl) throw new Error('WebGL is not available: render with --gl=swangle');
	const prog = gl.createProgram() as WebGLProgram;
	for (const [type, src] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]] as const) {
		const sh = gl.createShader(type) as WebGLShader;
		gl.shaderSource(sh, src);
		gl.compileShader(sh);
		if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh) ?? 'shader');
		gl.attachShader(prog, sh);
	}
	gl.linkProgram(prog);
	gl.useProgram(prog);
	gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
	gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
	const p = gl.getAttribLocation(prog, 'p');
	gl.enableVertexAttribArray(p);
	gl.vertexAttribPointer(p, 2, gl.FLOAT, false, 0, 0);
	const at = (name: string) => gl.getUniformLocation(prog, name);
	[pic, map].forEach((im, i) => {
		gl.activeTexture(gl.TEXTURE0 + i);
		gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
		gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, im);
		gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
		gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
		gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
		gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
		gl.uniform1i(at(i ? 'map' : 'pic'), i);
	});
	gl.uniform2f(at('texel'), 1 / map.width, 1 / map.height);
	return {gl, at, aspect: pic.width / pic.height};
};

export const Living: React.FC<{shot: ShotProps; camera: Camera; effect: Effect; seed: number}> = ({shot, camera, effect, seed}) => {
	const frame = useCurrentFrame();
	const {fps, width, height} = useVideoConfig();
	const canvas = useRef<HTMLCanvasElement>(null);
	const [scene, setScene] = useState<Scene | null>(null);
	const [wait] = useState(() => delayRender(`depth picture ${shot.id}`));

	useEffect(() => {
		let made: Scene | null = null;
		let gone = false;
		Promise.all([load(staticFile(shot.image)), load(staticFile(shot.depth as string))])
			.then(([pic, map]) => {
				if (gone || !canvas.current) return;
				made = start(canvas.current, pic, map);
				setScene(made);
			})
			.catch((e) => cancelRender(e));
		return () => {
			gone = true;
			made?.gl.getExtension('WEBGL_lose_context')?.loseContext(); // a browser tab only has room for a few of these
			continueRender(wait);
		};
	}, [shot.image, shot.depth, wait]);

	useLayoutEffect(() => {
		if (!scene) return;
		const {gl, at, aspect} = scene;
		const path = PATHS[camera] ?? PATHS['zoom-in'];
		const sec = shot.durationInFrames / fps;
		const far = Math.min(1.15, Math.max(0.6, sec / 4.5)); // short shots travel less, so every shot moves at a similar speed
		const p = interpolate(frame, [0, shot.durationInFrames], [0, 1], {easing: Easing.inOut(Easing.sin), extrapolateRight: 'clamp'});
		const go = ([a, b]: [number, number]) => (a + b) / 2 + (b - a) * (p - 0.5) * far;
		const zoom = Math.max(1, shot.view?.zoom ?? 1) * go(path.s);
		const frameAspect = width / height;
		const win: [number, number] = aspect > frameAspect ? [frameAspect / aspect / zoom, 1 / zoom] : [1 / zoom, aspect / frameAspect / zoom];
		// a hand-held breath on top of the move, so the picture is never frozen
		const breath = [Math.sin(frame / (fps * 1.9) + seed) * 0.12, Math.sin(frame / (fps * 2.7) + seed * 2) * 0.1];
		const x = go(path.x) + breath[0];
		const y = go(path.y) + breath[1];
		const keep = (c: number, half: number) => (half >= 0.5 ? 0.5 : Math.min(1 - half, Math.max(half, c)));
		gl.uniform2f(at('centre'), keep((shot.view?.x ?? 50) / 100 + x * win[0] * 0.035, win[0] / 2), keep((shot.view?.y ?? 50) / 100 + y * win[1] * 0.035, win[1] / 2));
		gl.uniform2f(at('window'), win[0], win[1]);
		gl.uniform2f(at('travel'), x * win[0] * 0.03, y * win[1] * 0.03);
		gl.uniform1f(at('dolly'), go(path.z));
		gl.uniform1f(at('focus'), shot.focus ?? 0.4);
		gl.uniform1f(at('t'), frame / fps + seed * 13);
		gl.uniform1f(at('aspect'), frameAspect);
		gl.uniform1f(at('strength'), 1);
		gl.uniform1i(at('effect'), LIVING_EFFECTS.indexOf(effect) + 1);
		gl.viewport(0, 0, width, height);
		gl.drawArrays(gl.TRIANGLES, 0, 3);
		gl.finish();
		continueRender(wait);
	}, [scene, frame, shot, camera, effect, seed, fps, width, height, wait]);

	return <canvas ref={canvas} width={width} height={height} style={{width: '100%', height: '100%'}} />;
};
