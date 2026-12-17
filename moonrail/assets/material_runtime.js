// One WebGL2 context per material set. Repaint only on size or material changes.
window.ForgeMaterials = (() => {
  const vertex = `#version 300 es
  void main(){
    vec2 v = vec2(gl_VertexID==1 ? 3. : -1., gl_VertexID==2 ? 3. : -1.);
    gl_Position=vec4(v,0.,1.);
  }`;
  const fragment = `#version 300 es
  precision highp float;
  uniform sampler2D page;
  uniform vec2 size;
  uniform float scale;
  uniform vec4 maskRect,tileRect,srcCaps,dstCaps;
  uniform vec3 upper,lower,metal,baseUpper,baseLower,baseMetal;
  uniform vec4 layers;
  uniform vec4 pattern;
  uniform vec2 segment;
  uniform int edgeCount;
  uniform vec3 path[161];
  uniform float perimeter;
  // The closest segment supplies the local arc coordinate, including concave edges.
  float arcAt(vec2 p){
    float best=1.e30, arc=0.;
    vec3 a=path[0];
    for(int i=1;i<=edgeCount;++i){
      vec3 b=path[i];
      vec2 v=b.xy-a.xy;
      float t=clamp(dot(p-a.xy,v)/max(dot(v,v),1.e-10),0.,1.);
      vec2 diff=p-(a.xy+t*v);
      float d=dot(diff,diff);
      if(d<best){best=d;arc=mix(a.z,b.z,t);}
      a=b;
    }
    return arc;
  }
  out vec4 color;
  float mapAxis(float x,float d,float s,float a,float b,float l,float r){
    if(x<l) return x*a/max(l,.0001);
    if(x>d-r) return s-(d-x)*b/max(r,.0001);
    return a+(x-l)*(s-a-b)/max(d-l-r,.0001);
  }
  // Project to the rectangle perimeter in logical pixels, clockwise from top left.
  float distanceAlong(vec2 p){
    vec2 delta=p-size*.5;
    vec2 point=delta/max(.0001,max(abs(delta.x)/size.x,abs(delta.y)/size.y)*2.)+size*.5;
    if(abs(delta.x)*size.y>abs(delta.y)*size.x)
      return delta.x>0. ? size.x+point.y : 2.*size.x+2.*size.y-point.y;
    return delta.y<0. ? point.x : 2.*size.x+size.y-point.x;
  }
  float grainAt(vec2 st){
    vec2 tc=tileRect.xy+fract(st)*tileRect.zw;
    return texture(page,tc/vec2(textureSize(page,0))).r-.502;
  }
  float lum(vec3 rgb){return dot(rgb,vec3(.299,.587,.114));}
  void main(){
    vec2 p=vec2(gl_FragCoord.x/scale,size.y-gl_FragCoord.y/scale);
    vec2 uv=p/size;
    vec2 source=vec2(
      mapAxis(p.x,size.x,maskRect.z,srcCaps.x,srcCaps.z,dstCaps.x,dstCaps.z),
      mapAxis(p.y,size.y,maskRect.w,srcCaps.y,srcCaps.w,dstCaps.y,dstCaps.w));
    vec2 texel=maskRect.xy+clamp(source,vec2(.5),maskRect.zw-.5);
    vec3 m=texture(page,texel/vec2(textureSize(page,0))).rgb;
    float t=clamp(uv.y+pattern.w*(uv.x-.5),0.,1.);
    float highlight=exp(-pow(abs(uv.x+.26*uv.y-.55)*6.,2.))*pattern.z;
    vec3 surface=mix(upper,lower,t)+layers.w*(m.b-lum(mix(baseUpper,baseLower,uv.y)))
       +grainAt(p/pattern.x)*layers.z+highlight;
    float lengthPx=edgeCount>0 ? perimeter : 2.*(size.x+size.y);
    float along=0.;
    if(m.g>0.) along=(edgeCount>0 ? arcAt(p) : distanceAlong(p))/lengthPx;
    float repeats=max(1.,round(lengthPx/pattern.y));
    float rimPattern=grainAt(vec2(along*repeats,.5));
    vec3 border=metal+layers.w*(m.b-lum(baseMetal))+layers.z*rimPattern+highlight;
    float inside=step(segment.x,along)*step(along,segment.y);
    vec2 alpha=clamp(m.rg*layers.xy*vec2(1.,inside),0.,1.);
    float a=alpha.x+alpha.y;
    vec3 rgb=(clamp(surface,0.,1.)*alpha.x+clamp(border,0.,1.)*alpha.y)/max(a,.0001);
    color=vec4(rgb,min(a,1.));
  }`;

  async function create(data){
    if(!data || data.schema!==1) throw Error('Missing Forge material atlas');
    const image=new Image();
    image.src=data.png;
    await image.decode();
    const canvas=document.createElement('canvas');
    const gl=canvas.getContext('webgl2',{premultipliedAlpha:false,antialias:false,depth:false});
    if(!gl) throw Error('WebGL2 unavailable');
    const program=gl.createProgram();
    for(const [type,source] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]){
      const s=gl.createShader(type);
      gl.shaderSource(s,source);
      gl.compileShader(s);
      if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
      gl.attachShader(program,s);
      gl.deleteShader(s);
    }
    gl.linkProgram(program);
    if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const texture=gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D,texture);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    if(gl.getError()!==gl.NO_ERROR)throw Error('Material texture upload failed');
    const locations=new Map();
    function loc(key){
      if(!locations.has(key))locations.set(key,gl.getUniformLocation(program,key));
      return locations.get(key);
    }
    const rgb=(key,value)=>gl.uniform3fv(loc(key),value.map(v=>v/255));
    // Edges are split at inset crossings at build time. Recompute lengths
    // after deformation, in logical pixels, before applying the repeat period.
    function uploadPath(part,W,H,caps){
      const points=part.rimPath;
      if(!points){gl.uniform1i(loc('edgeCount'),0);return;}
      if(points.length<3 || points.length>160)throw Error('Invalid rim path');
      const [,,w,h]=part.mask;
      const [a,b,c,d]=part.insets, [l,t,r,v]=caps;
      function fit(x,s,d,a,b,l,r){
        if(a>0&&x<a)return x*l/a;
        if(b>0&&x>s-b)return d-(s-x)*r/b;
        return l+(x-a)*(d-l-r)/(s-a-b);
      }
      const path=new Float32Array((points.length+1)*3);
      let length=0;
      for(let i=0;i<=points.length;i++){
        const [x,y]=points[i%points.length],j=i*3;
        path[j]=fit(x,w,W,a,c,l,r);
        path[j+1]=fit(y,h,H,b,d,t,v);
        if(i)length+=Math.hypot(path[j]-path[j-3],path[j+1]-path[j-2]);
        path[j+2]=length;
      }
      gl.uniform3fv(loc('path[0]'),path);
      gl.uniform1i(loc('edgeCount'),points.length);
      gl.uniform1f(loc('perimeter'),length);
    }
    let draws=0;
    function paint(ctx,name,opts={}){
      if(!Object.hasOwn(data.parts,name)||gl.isContextLost())return false;
      const part=data.parts[name], scale=opts.scale??1;
      const {width:w,height:h}=ctx.canvas;
      const W=w/scale,H=h/scale;
      const caps=opts.caps??part.insets;
      if(!(scale>0&&W>caps[0]+caps[2]&&H>caps[1]+caps[3]))return false;
      if(canvas.width<w)canvas.width=w;
      if(canvas.height<h)canvas.height=h;
      gl.viewport(0,0,w,h);
      gl.uniform2f(loc('size'),W,H);
      gl.uniform1f(loc('scale'),scale);
      gl.uniform4fv(loc('srcCaps'),part.insets);
      gl.uniform4fv(loc('dstCaps'),caps);
      gl.uniform4fv(loc('maskRect'),part.mask);
      gl.uniform4fv(loc('tileRect'),part.tile);
      rgb('baseUpper',part.top);rgb('baseLower',part.bottom);rgb('baseMetal',part.rim);
      rgb('upper',opts.top??part.top);rgb('lower',opts.bottom??part.bottom);
      rgb('metal',opts.rimColor??part.rim);
      gl.uniform4f(loc('layers'),opts.face??.32,opts.rim??.23,opts.grain??.075,opts.relief??.88);
      gl.uniform4f(loc('pattern'),Math.max(1,opts.period??32),Math.max(1,opts.rimPeriod??40),
                   opts.shine??.028,opts.slant??0);
      uploadPath(part,W,H,caps);
      gl.uniform2fv(loc('segment'),opts.segment??[0,1]);
      gl.drawArrays(gl.TRIANGLES,0,3);
      if(gl.isContextLost()||gl.getError()!==gl.NO_ERROR)return false;
      draws++;
      ctx.save();
      ctx.resetTransform();
      ctx.globalCompositeOperation='source-atop';
      ctx.drawImage(canvas,0,canvas.height-h,w,h,0,0,w,h);
      ctx.restore();
      return true;
    }
    return {paint,get draws(){return draws},dispose(){gl.deleteTexture(texture);gl.deleteProgram(program)}};
  }
  return {create};
})();
