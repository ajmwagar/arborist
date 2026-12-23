-- arborist LoC widget: same widget + filter (desktop=<id>; audience=owner)
-- Renders nothing when no audit snapshot is available. Data: arborist-loc.json
-- produced by tools/arborist-loc.py over VFS mounts; prom series arborist_loc_*.
return function(props)
  local snap = props and props.snapshot
  if not snap then return nil end
  local rows = {}
  for lang, lines in pairs(snap.by_language or {}) do
    rows[#rows + 1] = { lang = lang, lines = lines }
  end
  table.sort(rows, function(a, b) return a.lines > b.lines end)
  return { title = "Arborist · LoC", total = snap.total_lines, rows = rows,
           growth_7d = snap.growth_7d, consolidation = snap.consolidation_ratio }
end
