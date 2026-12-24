import type { PostHogConfig } from 'posthog-js/dist/module.slim.no-external.js'

// Public browser ingestion token shared with Network Games and Timeline.
const project = 'phc_UNExXdKhlVHaPkvO3h1cw9ynEF3KYxGJpeSh4wnAdbX'
type Event =
  | '$pageview'
  | 'robot_selected'
  | 'format_selected'
  | 'print_requested'
  | 'download_requested'
  | 'mcp_session_started'
  | 'design_updated'

interface Details {
  format?: string
  scope?: string
  source?: 'automatic' | 'manual' | 'editor' | 'agent'
}

function enabled(
  url: URL,
  browser: { doNotTrack: string | null; globalPrivacyControl?: boolean },
  host: string
) {
  return (
    url.protocol === 'https:' &&
    (url.hostname === host || url.hostname === 'www.' + host) &&
    browser.doNotTrack !== '1' &&
    !browser.globalPrivacyControl
  )
}

const config: Partial<PostHogConfig> = {
  api_host: 'https://us.i.posthog.com',
  person_profiles: 'always',
  // The router emits pageviews and the editor explicitly reports actions.
  capture_pageview: false,
  capture_pageleave: true,
  autocapture: false,
  disable_session_recording: true,
  advanced_disable_flags: true,
  respect_dnt: true,
}

export function analytics(production: boolean, host = 'printmytoy.app') {
  if (!production || !enabled(new URL(location.href), navigator, host)) return () => {}

  const client = import('posthog-js/dist/module.slim.no-external.js')
    .then(({ posthog }) => {
      posthog.init(project, config)
      return posthog
    })
    .catch(() => null)

  return (event: Event, robot: string, details: Details = {}) => {
    // Print Now changes history in the same tick. Snapshot the initiating URL
    // before waiting for the SDK so the click stays on the homepage.
    const properties = { $current_url: location.href, $pathname: location.pathname, robot, ...details }
    return client.then((ph) => ph?.capture(event, properties)).catch(() => {})
  }
}
