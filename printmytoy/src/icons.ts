const shapes: Record<string, string> = {
  copy: 'M9 8h12v13H9z M15 5V2H3v13h3',
  share: 'M12 15V2m-5 5 5-5 5 5M7 10H4v11h16V10h-3',
  external: 'M6 18 18 6M6 6h12v12',
  snap: 'M3 8h6l2 2H8v4h3l-2 2H3zM21 8h-4v2h-4v4h4v2h4M12 2v3M6 3l2 2M18 3l-2 2M12 22v-3M6 21l2-2M18 21l-2-2',
  clock: 'M12 2a10 10 0 1 0 0 20 10 10 0 1 0 0-20ZM12 6v6l4 2',
  pointer: 'M4 3l16 9-7 1 4 7-3 1-4-7-4 5z',
  cube: 'M12 2 2.8 7v10L12 22l9.2-5V7L12 2Zm0 20V12m-9.2-5L12 12l9.2-5',
  expand: 'M21 9V3h-6m6 0-7 7M3 15v6h6m-6 0 7-7',
  close: 'm6 6 12 12M6 18 18 6',
  book: 'M12 6C9 4 6 4 2 5v14c4-1 7-1 10 1 3-2 6-2 10-1V5c-4-1-7-1-10 1v14',
  full: 'M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5',
  back: 'M20 12H4m7-7-7 7 7 7',
  left: 'M20 12H4m7-7-7 7 7 7',
  right: 'M4 12h16m-7-7 7 7-7 7',
  down: 'm5 9 7 7 7-7',
  reset: 'M4 10a8 8 0 1 1 .8 6M4 4v6h6',
  hand: 'M8 11V5a1.5 1.5 0 0 1 3 0v5-7a1.5 1.5 0 0 1 3 0v7-5a1.5 1.5 0 0 1 3 0v6-3a1.5 1.5 0 0 1 3 0v6a7 7 0 0 1-13 4l-4-6q0-3 3-1l2 2z',
  run: 'M15 5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 1 0 0 3ZM6 10l3-3 4 1 3 4h5M13 8l-3 6 5 2 1 5M10 14l-3 4H2',
  layers: 'm2 8 10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5',
  drag: 'M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3m14-6 3 3-3 3',
  print: 'M6 8V3h12v5M6 17H3V8h18v9h-3M6 14h12v7H6zM17 11h1',
  sliders:
    'M3 6h3m4 0h11M3 12h11m4 0h3M3 18h5m4 0h9M8 4a2 2 0 1 0 0 4 2 2 0 1 0 0-4Zm8 6a2 2 0 1 0 0 4 2 2 0 1 0 0-4Zm-6 6a2 2 0 1 0 0 4 2 2 0 1 0 0-4Z',
  undo: 'M4 5v6h6M4 11c3-4 6-5 10-4 4 1 6 4 6 10',
  redo: 'M20 5v6h-6m6 0c-3-4-6-5-10-4-4 1-6 4-6 10',
  download: 'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',
}
for (const el of document.querySelectorAll<HTMLElement>('[data-icon]')) {
  el.innerHTML =
    '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.8"><path d="' +
    shapes[el.dataset.icon!] +
    '"/></svg>'
}
