"""The page, preview and print kit should agree on each editable part."""
import io
import json
import shutil
import subprocess
import zipfile
from dataclasses import replace

import numpy as np
import pytest

from armature import armory, build, profiles, sets
from armature.fit import Figure, overlap
from armature.skeleton import WAIST_MAX
from armature.scale import S
from armature.solids import read_stl


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node to exercise editor controls")
def test_editor_and_solids_agree_on_all_handles():
    script = """
      globalThis.ARMATURE={profiles:JSON.parse(process.argv[1])};
      const {adjust,boundVisor,combinePlates,shinPlates,dragSpan,section,validProfile,markFor,profileValues,withOutline}=await import('./armory/sections.mjs');
      const results={};
      for(const [site,config] of Object.entries(ARMATURE.profiles)) {
        const base=['gem',5,5,0,1,0];
        if(site==='upper_arm') base.push('08');
        let p=config.defaults;
        if(site==='shin') {
          for(const j of [0,2,4]) {
            const end=adjust(p,j,config.limits[j][1],config).values;
            const travel=(section(end,j/2,config).right-section(p,j/2,config).right)*10*config.scale;
            if(Math.round(dragSpan(p[j],j,travel,config))!==end[j] ||
               Math.round(dragSpan(end[j],j,-travel,config))!==p[j]) throw Error('shin drag '+j);
          }
        }
        for(const j of [0,1,2,3,4,5,6,7,8,9,12,13,14]){
          p=adjust(p,j,config.limits[j][1],config).values;
          const spec=withOutline(base,p);
          if(!validProfile(spec,config) || markFor(spec)!==markFor(base) ||
             String(profileValues(spec))!==String(p)) throw Error(site+' '+j);
        }
        if(site==='shin') {
          const pair=shinPlates([],config);
          pair[1]=p;
          const split=withOutline(base,combinePlates(pair));
          if(!validProfile(split,config) || split.length!==36 ||
             validProfile([...split.slice(0,-1),2],config)) throw Error('independent plates');
          if(combinePlates([p,p]).length!==15) throw Error('matching plates');
        }
        if(site==='head') {
          for(const lens of [[0,192,90,35,18],[1,192,14,-35,32],[2,160,90,12,12],[3,160,70,0,32]]) {
            const fixed=boundVisor(lens,config.visor);
            if(validProfile(withOutline(base,[...p,...lens]),config) ||
               !validProfile(withOutline(base,[...p,...fixed]),config) ||
               fixed[2]+Math.abs(fixed[3])*2>112) throw Error('visor limits');
          }
        }
        results[site]=[p,[0,1,2].map(i=>{
          const s=section(p,i,config);
          return [s.height,s.left,s.right,s.back,s.front];
        })];
      }
      console.log(JSON.stringify(results));
    """
    rendered = json.loads(subprocess.check_output(
        ["node", "--input-type=module", "-e", script, json.dumps(profiles.editor_data())],
        cwd=build.ROOT, text=True))
    assert set(rendered) == {site for site, _ in armory.SLOTS.values()}
    for site, (config, _) in profiles.editors().items():
        values, sections = rendered[site]
        assert np.allclose(sections, config.sections(values))
        for j in range(15):
            invalid = values.copy()
            invalid[j] = config.limits[j][1]+1
            with pytest.raises(ValueError):
                config.sections(invalid)


def test_edited_kit_preserves_number_and_asymmetric_outlines(tmp_path):
    sites = profiles.editors()
    slots = {slot: ["sleek", 5, 5, 0, 1, 0] for slot in armory.SLOTS}
    selected = []
    for slot, (site, side) in armory.SLOTS.items():
        if site not in sites or side == "R":
            continue
        selected.append(slot)
        p = sites[site][0]
        values = p.defaults.copy()
        values[2] = p.limits[2][1]
        values[9:12] = [60]*3
        slots[slot].extend(values)
        if site == "upper_arm":
            slots[slot].append("08")
        if len(selected)%2:
            slots[slot][0] = "gem"
    design = dict(version=1, palette=["#112233"]*5, slots=slots)
    with zipfile.ZipFile(io.BytesIO(armory.kit(design, selected))) as archive:
        assert json.loads(archive.read("design.json")) == design
        for slot in selected:
            pieces = armory.resolve(slot, slots[slot])
            assert len(json.loads(armory.preview(slot, tuple(slots[slot])))) == len(pieces)
            for part in pieces:
                spool = "primary" if part.color == "armor" else part.color
                name = f"{spool}-112233/{slot}-{part.name}.stl"
                actual = read_stl(archive.extract(name, tmp_path))
                expected = next(iter(part.prints().values())).scale(S)
                assert len(actual.decompose()) == 1
                assert actual.volume() == pytest.approx(expected.volume(), rel=1e-5)
    number = slots["upper_armL"]
    number[0] = "ridge"
    assert armory.resolve("upper_armL", number)[0].solid.volume() == pytest.approx(
        armory.resolve("upper_armL", number[:6]+["08"])[0].solid.volume())


def test_fully_edited_neighbors_clear_each_other():
    """Exercise the interfaces between the three groups of outline builders."""
    stock = sets.load("sleek")
    shaped = {}
    for site, (p, _) in profiles.editors().items():
        values = p.defaults.copy()
        values[:6] = [hi for lo, hi in p.limits[:6]]
        values[9:] = [0, 0, 0, 1, 1, 1]
        style = "gem" if site in ("head", "chest_back", "upper_arm", "pelvis", "shin") else "sleek"
        slot = site+"L" if site in armory.PAIR else site
        shaped[site] = armory.resolve(slot, [style, 5, 5, 0, 1, 0, *values])
    head = replace(stock.end("head"), parts=shaped.pop("head"))
    foot = replace(stock.end("foot"), parts=shaped.pop("foot"))
    sleeve = armory.resolve("forearmL", ["gem", 5, 5, 0, 1, 0,
                            150, 150, 150, 150, 188, 188, 0, 61, 152, 0, 0, 0, 0, 0, 0])
    figure = Figure(replace(stock, worn=stock.worn | shaped | {"forearm": sleeve}))
    assert overlap(figure.armor.on("chest"), figure.armor.on("chest_back")) < .01
    for angle in (-25, 25):
        assert figure.head(head, nod=angle) < 1.5
    assert figure.head(head, turn=90) < 1.5
    assert overlap(figure.torso_over_hips(WAIST_MAX), figure.hips) < .3
    for bend in (0, 45, 90):
        assert figure.arm(bend, 90, True) < .3
        assert figure.elbow(sleeve[0].solid, bend, 90, 0, True) < .3
        assert max(figure.leg(bend, 100)) < .3
        assert figure.knee(bend, 30) < .3
    for pitch, roll in ((-27, 0), (27, 0), (0, -30), (0, 30)):
        assert figure.ankle(foot, pitch, roll) < 1.5


@pytest.mark.parametrize("style", ["sleek", "gem"])
def test_calf_profile_survives_export_without_changing_the_shin(tmp_path, style):
    p = profiles.editors()["shin"][0]
    calf = p.defaults.copy()
    calf[0] = p.limits[0][1]
    slots = {slot: [style, 5, 5, 0, 1, 0] for slot in armory.SLOTS}
    slots["shinR"] += p.defaults + calf
    design = dict(version=1, palette=["#abcdef"]*5, slots=slots)
    with zipfile.ZipFile(io.BytesIO(armory.kit(design, ["shinR"]))) as archive:
        assert json.loads(archive.read("design.json")) == design
        front, back = armory.resolve("shinR", slots["shinR"])
        stock = armory.resolve("shinL", slots["shinL"])[0]
        assert front.solid.volume() == pytest.approx(stock.solid.volume())
        path = archive.extract("primary-abcdef/shinR-shin_back.stl", tmp_path)
        expected = back.prints()["shin_back_right"].scale(S)
        on_bed = expected.translate((0, 0, -expected.bounding_box()[2]))
        assert read_stl(path).bounding_box() == pytest.approx(on_bed.bounding_box(), abs=.0001)
    for bad in (slots["shinR"][:-1], slots["shinR"][:-1]+[2]):
        with pytest.raises(ValueError):
            armory.resolve("shinR", bad)


def test_custom_visor_preview_and_saved_kit(tmp_path):
    head = profiles.editors()["head"][0]
    slots = {slot: ["gem", 5, 5, 0, 1, 0] for slot in armory.SLOTS}
    base = slots["head"]+head.defaults
    slots["head"] = base+[0, 192, 90, 8, 18]
    design = dict(version=1, palette=["#112233"]*5, slots=slots)
    preview = json.loads(armory.preview("head", tuple(slots["head"])))
    assert [p["m"] for p in preview] == ["armor", "trim"]
    with zipfile.ZipFile(io.BytesIO(armory.kit(design, ["head"]))) as archive:
        assert json.loads(archive.read("design.json")) == design
        assert len([n for n in archive.namelist() if n.endswith(".stl")]) == 2
        for part in armory.resolve("head", slots["head"]):
            name = next(n for n in archive.namelist() if n.endswith("-"+part.name+".stl"))
            printed = read_stl(archive.extract(name, tmp_path))
            assert printed.volume() == pytest.approx(part.solid.volume()*S**3, rel=1e-5)
    for lens in ([1, 120], [0, 192, 90, 12, 18], [4, 120, 60, 0, 15],
                 [1, 160, 46, 0, 24], [2, 120, 14, 0, 12], [3, 161, 55, 0, 18]):
        with pytest.raises(ValueError):
            armory.resolve("head", base+lens)
    with pytest.raises(ValueError):
        armory.resolve("footL", slots["head"])


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node to exercise editor controls")
def test_boot_dial_accepts_old_and_new_recipes():
    config = profiles.editor_data()["foot"]
    script = """
      globalThis.ARMATURE={};
      const {bootProfile,validProfile}=await import('./armory/sections.mjs');
      const c=JSON.parse(process.argv[1]), base=['gem',5,5,0,1,0];
      const old=[119,105,129,93,116,41,14,191,251,14,14,14,0,1,0];
      if(!validProfile([...base,...old],c) || bootProfile(old,c)!==27 ||
         bootProfile([],c)!==50) throw Error('boot migration');
      for(const n of [-1,0,1,27,50,100,101,1.2,true]) {
        if(validProfile([...base,n],c)!==(Number.isInteger(n)&&n>=0&&n<=100))
          throw Error('boot value '+n);
      }
    """
    subprocess.run(["node", "--input-type=module", "-e", script, json.dumps(config)],
                   cwd=build.ROOT, check=True)
    for n in (0, 27, 100):
        spec = ("gem", 5, 5, 0, 1, 0, n)
        assert len(json.loads(armory.preview("footL", spec))) == 1
