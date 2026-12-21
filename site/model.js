// Interactive 3D model of Gangotri Glacier: Copernicus DEM heights with a Sentinel-2 texture.
// Files beside this script: model.json, heights.json (metres, one row per line, row 0 north), texture.jpg, bands.jpg.
{
  const box = document.getElementById("model");
  const msg = document.getElementById("loadmsg");
  const bar = document.getElementById("loadbar");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

  function fail(text) {
    box.innerHTML = '<img src="gangotri_3d.jpg" alt="Static 3D view of Gangotri Glacier" style="width:100%;height:100%;object-fit:contain;background:#fff">' +
      '<p style="position:absolute;left:12px;bottom:8px;margin:0;font-size:13px;color:#14243a">' + text + '</p>';
  }

  // fetch several files and show bytes received
  async function getAll(names) {
    const got = new Array(names.length).fill(0);
    const total = 1600000; // approximate size of all files together
    const show = () => {
      const sum = got.reduce((a, b) => a + b, 0);
      bar.style.width = Math.min(100, sum / total * 100) + "%";
      msg.textContent = "Loading the 3D model… " + (sum / 1e6).toFixed(1) + " MB";
    };
    return Promise.all(names.map(async (n, k) => {
      const r = await fetch(n);
      if (!r.ok) throw new Error(n + " " + r.status);
      const rd = r.body.getReader(), parts = [];
      for (;;) {
        const { done, value } = await rd.read();
        if (done) break;
        parts.push(value); got[k] += value.length; show();
      }
      return new Blob(parts);
    }));
  }

  async function start() {
    if (!window.THREE || !THREE.OrbitControls) return fail("The 3D viewer could not load; this is the static view.");
    const probe = document.createElement("canvas");
    if (!(probe.getContext("webgl2") || probe.getContext("webgl"))) return fail("This browser has no WebGL; this is the static view.");

    const [mj, hb, tj, bj] = await getAll(["model.json", "heights.json", "texture.jpg", "bands.jpg"]);
    const M = JSON.parse(await mj.text());
    const H = Float32Array.from(JSON.parse(await hb.text()).flat());
    const [texImg, bandImg] = await Promise.all([tj, bj].map(b => createImageBitmap(b, { imageOrientation: "flipY" })));

    const W = M.width_m / 1000, D = M.height_m / 1000, base = M.elev_min / 1000;
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.outputEncoding = THREE.sRGBEncoding;
    box.querySelector("#load").remove();
    box.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 400);
    scene.add(new THREE.HemisphereLight(0xffffff, 0x3a4250, 0.75));
    const sun = new THREE.DirectionalLight(0xffffff, 0.55);
    sun.position.set(-30, 40, 30); // from the south-west, as in the satellite image
    scene.add(sun);

    // terrain mesh
    const geo = new THREE.PlaneGeometry(W, D, M.cols - 1, M.rows - 1);
    geo.rotateX(-Math.PI / 2); // north is -z
    const pos = geo.attributes.position;
    let ex = 1.6;
    const setHeights = () => {
      for (let i = 0; i < pos.count; i++) pos.setY(i, (H[i] / 1000 - base) * ex);
      pos.needsUpdate = true;
      geo.computeVertexNormals();
    };
    setHeights();
    const mkTex = img => {
      const t = new THREE.Texture(img);
      t.flipY = false; // already flipped by createImageBitmap
      t.encoding = THREE.sRGBEncoding;
      t.anisotropy = renderer.capabilities.getMaxAnisotropy();
      t.needsUpdate = true;
      return t;
    };
    const tex = { sat: mkTex(texImg), band: mkTex(bandImg) };
    const mat = new THREE.MeshLambertMaterial({ map: tex.sat });
    const mesh = new THREE.Mesh(geo, mat);
    scene.add(mesh);

    // height at a fractional grid position
    const hAt = (u, v) => {
      const c = Math.round(u * (M.cols - 1)), r = Math.round(v * (M.rows - 1));
      return (H[r * M.cols + c] / 1000 - base) * ex;
    };
    const world = (u, v) => new THREE.Vector3((u - 0.5) * W, hAt(u, v), (v - 0.5) * D);

    // labels as HTML over the canvas
    const labels = M.labels.map(l => {
      const el = document.createElement("div");
      el.className = "lab";
      const b = document.createElement("b"); b.textContent = l.name;
      const s = document.createElement("span"); s.textContent = l.note;
      el.append(b, s, document.createElement("em"), document.createElement("i"));
      box.appendChild(el);
      return { ...l, el };
    });

    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = !reduce;
    controls.dampingFactor = 0.08;
    controls.maxPolarAngle = 1.42;
    controls.minDistance = 4;
    controls.maxDistance = 90;
    controls.autoRotateSpeed = 0.6;

    const relief = () => (M.elev_max - M.elev_min) / 1000 * ex;
    const home = () => { // step back on narrow screens so the whole basin fits; closer on wide, short ones
      const k = camera.aspect > 2 ? 0.9 : Math.max(1, 1.45 / camera.aspect), tgt = new THREE.Vector3(0, relief() * 0.25, 0);
      return { pos: new THREE.Vector3(-17, relief() + 27 - relief() * 0.25, 38).multiplyScalar(k).add(tgt), tgt };
    };
    const glacier = () => {
      const g = M.labels.find(l => l.id === "gaumukh"), t = M.labels.find(l => l.id === "trunk");
      const a = world(g.u, g.v), b = world(t.u + 0.12, t.v + 0.12);
      const dir = a.clone().sub(b).setY(0).normalize();
      return { pos: a.clone().add(dir.multiplyScalar(4.5)).add(new THREE.Vector3(0, 3.2, 0)), tgt: b };
    };

    let tween = null;
    const go = v => {
      if (reduce) { camera.position.copy(v.pos); controls.target.copy(v.tgt); controls.update(); return; }
      tween = { t0: performance.now(), p0: camera.position.clone(), q0: controls.target.clone(), v };
    };
    const resize = () => {
      const w = box.clientWidth, h = box.clientHeight;
      renderer.setSize(w, h, false);
      camera.aspect = w / h; camera.updateProjectionMatrix();
    };
    resize();
    const h0 = home();
    camera.position.copy(h0.pos); controls.target.copy(h0.tgt); controls.update();
    const ro = new ResizeObserver(resize); ro.observe(box);

    const v = new THREE.Vector3(), p = new THREE.Vector3();
    const seen = a => { // march from the label towards the camera; hidden if terrain rises above the ray
      const c = camera.position, n = 80;
      for (let k = 2; k < n; k++) {
        p.lerpVectors(a, c, k / n);
        const u = p.x / W + 0.5, w = p.z / D + 0.5;
        if (u < 0 || u > 1 || w < 0 || w > 1) continue;
        if (hAt(u, w) > p.y + 0.05) return false;
      }
      return true;
    };
    const placeLabels = () => {
      const w = box.clientWidth, h = box.clientHeight;
      for (const l of labels) {
        const a = world(l.u, l.v);
        v.copy(a).project(camera);
        const vis = v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05 && seen(a);
        l.el.style.visibility = vis ? "visible" : "hidden";
        l.el.style.transform = `translate(${(v.x + 1) / 2 * w}px, ${(1 - v.y) / 2 * h}px) translate(-50%, -100%) translateY(6px)`;
      }
    };

    let visible = true;
    const io = new IntersectionObserver(e => { visible = e[0].isIntersecting; }); io.observe(box);
    // a page that frames this one (the stand-alone presentation) can pause drawing while its slide is hidden
    let paused = false;
    addEventListener("message", e => { if (e.source === parent && e.data && e.data.twin) paused = e.data.twin === "pause"; });
    const loop = now => {
      requestAnimationFrame(loop);
      if (!visible || paused) return;
      if (tween) {
        const k = Math.min(1, (now - tween.t0) / 1400), e = k < 0.5 ? 2 * k * k : 1 - ((-2 * k + 2) ** 2) / 2;
        camera.position.lerpVectors(tween.p0, tween.v.pos, e);
        controls.target.lerpVectors(tween.q0, tween.v.tgt, e);
        if (k === 1) tween = null;
      }
      controls.update();
      renderer.render(scene, camera);
      placeLabels();
    };
    requestAnimationFrame(loop);

    // controls
    const $ = id => document.getElementById(id);
    const press = (b, on) => b.setAttribute("aria-pressed", on);
    const legend = $("legend");
    legend.innerHTML = "";
    for (const g of M.legend) {
      const s = document.createElement("span"), i = document.createElement("i");
      i.style.background = g.color;
      s.append(i, `${g.from.toLocaleString("en-IN")}–${g.to.toLocaleString("en-IN")} m`);
      legend.appendChild(s);
    }
    $("vSat").onclick = () => { mat.map = tex.sat; mat.needsUpdate = true; press($("vSat"), true); press($("vBand"), false); legend.classList.remove("show"); };
    $("vBand").onclick = () => { mat.map = tex.band; mat.needsUpdate = true; press($("vSat"), false); press($("vBand"), true); legend.classList.add("show"); };
    $("ex").oninput = e => { ex = +e.target.value; $("exv").textContent = ex.toFixed(1); setHeights(); };
    $("vLab").onclick = () => { const on = box.classList.toggle("hide-labels"); press($("vLab"), !on); };
    $("vRot").onclick = () => { controls.autoRotate = !controls.autoRotate; press($("vRot"), controls.autoRotate); };
    if (reduce) $("vRot").hidden = true;
    $("vGlac").onclick = () => go(glacier());
    $("vReset").onclick = () => go(home());
    renderer.domElement.addEventListener("pointerdown", () => { tween = null; });
    $("ctl").hidden = false;
  }

  start().catch(e => { console.error(e); fail("The 3D model could not load; this is the static view."); });
}
