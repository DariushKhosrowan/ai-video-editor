# number_grid — numbers 1…N that light up (viral-v2)

Built for "Did AI Just Solve Math's Biggest Mystery?" (Riemann hypothesis, Dec 2026). Reusable for any
"which numbers…" beat: primes, multiples, even/odd, lucky numbers, years in a list.

- The grid of 1…`count` (10–100, 10 per row) rises over a dimmed photo (`image`, dim ≤ 0.55, PRINCIPLES #20).
- On `highlight_at` (a word of `say`) the chosen numbers light up one after another — `highlight: primes`
  (default) or `highlight: list` with `numbers: [...]` — and the others fade back.
- A corner counter counts the lit cells. The cascade lasts at most ~1.4 s, so the count always lands (PRINCIPLES #23).
- `strike_at` crosses out the unlit numbers like the sieve of Eratosthenes; `caption` / `caption_at` add a line.
- `color`: accent (default) | danger | good. `counter_label` names the count.

```yaml
- template: number_grid
  say: Prime numbers. Two, three, five, seven. You can't split them evenly.
  title: The *prime* numbers
  count: 60
  highlight: primes
  highlight_at: Two
  strike_at: split
  counter_label: primes up to 60
  image: img/b022-chalkboard.jpg
```

Gallery: `examples/science-kit` (both modes). Test: `tests/test_number_grid.py`.
