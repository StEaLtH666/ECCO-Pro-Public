"""Static YAML scanning: where plain YAML and Home Assistant's package merge disagree (no Home Assistant import; runs anywhere).

THE CLASS (found on the real Home Assistant 2026.12.2, `homeassistant.config._recursive_merge`): a package is not copied into the
configuration, it is MERGED, and the merge recurses only through mappings:
  * an EMPTY MAPPING under a mapping is skipped (`if not pack_conf: continue`), so `selector: {boolean: {}}` arrives as `selector: {}`
    ('Only one type can be specified'), `ecco_flag: {}` under `input_boolean:` creates no helper, `attributes: {}` vanishes;
  * every LIST met on the way (including the top-level domain lists: template, automation, ...) goes through `remove_falsy`:
    items that are falsy (0, false, '', null, {}, []) are DROPPED;
  * a scalar key already set by an earlier package is a DUPLICATE (the package is refused with 'defined multiple times').
`predict_losses(path)` finds every such place in a file with its line number. The dynamic proof (the real merge, diffed against an
ideal merge) is in merge_validator.py; the two must agree.
"""
from __future__ import annotations

import yaml


class _L(yaml.SafeLoader):
    pass


def _any_tag(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return "<!" + suffix + ":" + str(loader.construct_scalar(node)) + ">"
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_mapping(node)


_L.add_multi_constructor("!", _any_tag)


def plain_load(path):
    """What every plain-YAML model and test sees: PyYAML safe_load; unknown tags (!secret, !include...) become '<!tag:value>'."""
    with open(path, encoding="utf-8") as f:
        return yaml.load(f, Loader=_L)


def _scalar_value(node):
    c = yaml.constructor.SafeConstructor()
    try:
        return c.construct_object(node, deep=True)
    except Exception:
        return node.value


def _walk(node, path, via_maps, out, ctx):
    """via_maps: every ancestor so far is a mapping (the merge recurses through this node). ctx collects structural facts."""
    if isinstance(node, yaml.MappingNode):
        seen: dict = {}
        if not node.value and path:
            out.append({"kind": "EMPTY_MAPPING", "path": ".".join(map(str, path)), "line": node.start_mark.line + 1,
                        "dropped_by_merge": via_maps})
        for k, v in node.value:
            kv = _scalar_value(k) if isinstance(k, yaml.ScalarNode) else repr(k)
            if k.tag == "tag:yaml.org,2002:merge":
                ctx["merge_keys"].append({"path": ".".join(map(str, path)), "line": k.start_mark.line + 1})
            if kv in seen:
                ctx["duplicate_keys"].append({"path": ".".join(map(str, path + [kv])), "line": k.start_mark.line + 1,
                                              "first_line": seen[kv]})
            seen[kv] = k.start_mark.line + 1
            _walk(v, path + [kv], via_maps, out, ctx)
    elif isinstance(node, yaml.SequenceNode):
        for i, v in enumerate(node.value):
            if via_maps and isinstance(v, yaml.ScalarNode):
                val = _scalar_value(v)
                if not val:
                    out.append({"kind": "FALSY_LIST_ITEM", "path": ".".join(map(str, path + [i])), "line": v.start_mark.line + 1,
                                "dropped_by_merge": True, "value": repr(val)[:40]})
            elif via_maps and isinstance(v, (yaml.MappingNode, yaml.SequenceNode)) and not v.value:
                out.append({"kind": "FALSY_LIST_ITEM", "path": ".".join(map(str, path + [i])), "line": v.start_mark.line + 1,
                            "dropped_by_merge": True, "value": "{}" if isinstance(v, yaml.MappingNode) else "[]"})
            # inside a list the merge does not recurse: mappings in items are copied as they are
            _walk(v, path + [i], False, out, ctx)


def scan_text(text: str) -> dict:
    """Structural findings of one YAML text: empty mappings, falsy list items, merge keys, duplicate keys, anchors and aliases."""
    root = yaml.compose(text, Loader=_L)
    out: list[dict] = []
    ctx = {"merge_keys": [], "duplicate_keys": []}
    if root is not None:
        _walk(root, [], True, out, ctx)
    anchors, aliases = [], []
    for ev in yaml.parse(text, Loader=_L):
        if isinstance(ev, yaml.AliasEvent):
            aliases.append({"anchor": ev.anchor, "line": ev.start_mark.line + 1})
        elif getattr(ev, "anchor", None):
            anchors.append({"anchor": ev.anchor, "line": ev.start_mark.line + 1})
    return {"items": out, "merge_keys": ctx["merge_keys"], "duplicate_keys": ctx["duplicate_keys"], "anchors": anchors, "aliases": aliases}


def predict_losses(path) -> dict:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    r = scan_text(text)
    r["dropped"] = [i for i in r["items"] if i.get("dropped_by_merge")]
    r["harmless_empty"] = [i for i in r["items"] if i["kind"] == "EMPTY_MAPPING" and not i.get("dropped_by_merge")]
    return r
