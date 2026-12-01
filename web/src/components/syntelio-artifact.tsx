"use client";

import { useEffect, useRef, useState } from "react";

const vertexShader = "attribute vec2 a_position;\nvoid main(){gl_Position=vec4(a_position,0.0,1.0);}";

const fragmentShader = [
  "precision highp float;",
  "uniform vec2 u_resolution;",
  "uniform float u_time;",
  "float sdSphere(vec3 p,float r){return length(p)-r;}",
  "float sdTorus(vec3 p,vec2 t){vec2 q=vec2(length(p.xz)-t.x,p.y);return length(q)-t.y;}",
  "mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}",
  "float scene(vec3 p){",
  "  p.xz=rot(u_time*0.18)*p.xz;",
  "  float orb=sdSphere(p,0.72);",
  "  vec3 a=p; a.yz=rot(0.84)*a.yz; a.xz=rot(0.12)*a.xz;",
  "  vec3 b=p; b.xy=rot(1.08)*b.xy; b.yz=rot(-0.38)*b.yz;",
  "  float ringA=sdTorus(a,vec2(0.96,0.026));",
  "  float ringB=sdTorus(b,vec2(1.02,0.014));",
  "  return min(orb,min(ringA,ringB));",
  "}",
  "vec3 normalAt(vec3 p){",
  "  vec2 e=vec2(0.0015,0.0);",
  "  return normalize(vec3(scene(p+e.xyy)-scene(p-e.xyy),scene(p+e.yxy)-scene(p-e.yxy),scene(p+e.yyx)-scene(p-e.yyx)));",
  "}",
  "void main(){",
  "  vec2 uv=(gl_FragCoord.xy-0.5*u_resolution)/min(u_resolution.x,u_resolution.y);",
  "  vec3 ro=vec3(0.0,0.0,3.25);",
  "  vec3 rd=normalize(vec3(uv,-2.3));",
  "  float t=0.0; float hit=0.0; vec3 p=ro;",
  "  for(int i=0;i<92;i++){p=ro+rd*t;float d=scene(p);if(d<0.0015){hit=1.0;break;}t+=d*0.82;if(t>6.0)break;}",
  "  if(hit<0.5){gl_FragColor=vec4(0.0);return;}",
  "  vec3 n=normalAt(p);",
  "  vec3 lightA=normalize(vec3(-0.65,0.82,1.1));",
  "  float diff=max(dot(n,lightA),0.0);",
  "  float rim=pow(1.0-max(dot(n,-rd),0.0),2.8);",
  "  float spec=pow(max(dot(reflect(-lightA,n),-rd),0.0),48.0);",
  "  float edge=mix(0.0,1.0,smoothstep(0.65,0.95,abs(n.y)));",
  "  vec3 pearl=vec3(0.72,0.83,1.0);",
  "  vec3 electric=vec3(0.16,0.38,1.0);",
  "  vec3 rose=vec3(0.94,0.50,0.68);",
  "  vec3 base=mix(electric,pearl,clamp(0.28+0.62*(n.y*0.5+0.5),0.0,1.0));",
  "  base=mix(base,rose,clamp((p.y+0.45)*0.22,0.0,0.34));",
  "  base*=0.56+0.54*diff;",
  "  base+=vec3(0.55,0.70,1.0)*spec*1.35;",
  "  base+=mix(electric,rose,0.52)*rim*0.7;",
  "  base+=vec3(0.20,0.46,1.0)*edge*0.12;",
  "  float alpha=clamp(0.68+rim*0.35+spec*0.24,0.0,1.0);",
  "  gl_FragColor=vec4(pow(max(base,0.0),vec3(0.88)),alpha);",
  "}"
].join("\n");

function compile(gl: WebGLRenderingContext, type: number, source: string): WebGLShader {
  const shader = gl.createShader(type);
  if (!shader) throw new Error("Unable to create WebGL shader");
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const message = gl.getShaderInfoLog(shader) || "WebGL shader compilation failed";
    gl.deleteShader(shader);
    throw new Error(message);
  }
  return shader;
}

export function SyntelioArtifact() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [fallback, setFallback] = useState(false);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const gl = canvas.getContext("webgl", { alpha: true, antialias: true, premultipliedAlpha: false });
    if (!gl) {
      setFallback(true);
      return;
    }

    let program: WebGLProgram | null = null;
    let frame = 0;
    let observer: ResizeObserver | null = null;
    let disposed = false;
    try {
      const vs = compile(gl, gl.VERTEX_SHADER, vertexShader);
      const fs = compile(gl, gl.FRAGMENT_SHADER, fragmentShader);
      program = gl.createProgram();
      if (!program) throw new Error("Unable to create WebGL program");
      gl.attachShader(program, vs);
      gl.attachShader(program, fs);
      gl.linkProgram(program);
      gl.deleteShader(vs);
      gl.deleteShader(fs);
      if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program) || "WebGL program link failed");

      const buffer = gl.createBuffer();
      if (!buffer) throw new Error("Unable to create WebGL geometry buffer");
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1,1,-1,-1,1,-1,1,1,-1,1,1]), gl.STATIC_DRAW);
      gl.useProgram(program);
      const position = gl.getAttribLocation(program, "a_position");
      gl.enableVertexAttribArray(position);
      gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
      const resolution = gl.getUniformLocation(program, "u_resolution");
      const time = gl.getUniformLocation(program, "u_time");

      const render = (now: number) => {
        if (disposed) return;
        const rect = canvas.getBoundingClientRect();
        const ratio = Math.min(window.devicePixelRatio || 1, 1.75);
        const width = Math.max(1, Math.round(rect.width * ratio));
        const height = Math.max(1, Math.round(rect.height * ratio));
        if (canvas.width !== width || canvas.height !== height) {
          canvas.width = width;
          canvas.height = height;
          gl.viewport(0, 0, width, height);
        }
        gl.clearColor(0, 0, 0, 0);
        gl.clear(gl.COLOR_BUFFER_BIT);
        gl.useProgram(program);
        gl.uniform2f(resolution, width, height);
        gl.uniform1f(time, now * 0.00035);
        gl.drawArrays(gl.TRIANGLES, 0, 6);
      };

      const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      const loop = (now: number) => {
        render(now);
        if (!reducedMotion) frame = window.requestAnimationFrame(loop);
      };
      observer = new ResizeObserver(() => render(performance.now()));
      observer.observe(canvas);
      frame = window.requestAnimationFrame(loop);
      canvas.dataset.webgl = "ready";
    } catch {
      setFallback(true);
    }

    return () => {
      disposed = true;
      if (frame) window.cancelAnimationFrame(frame);
      observer?.disconnect();
      if (program) gl.deleteProgram(program);
    };
  }, []);

  return (
    <div className="syntelio-artifact" data-testid="syntelio-3d-artifact">
      <canvas ref={canvasRef} aria-hidden="true" />
      {fallback ? <div className="syntelio-artifact-fallback" aria-hidden="true" /> : null}
    </div>
  );
}
