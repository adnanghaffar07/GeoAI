import type { ReactNode } from 'react'
import { CircleAlert, CircleHelp, CircleMinus, CloudRain, Snowflake, Sun, TriangleAlert, type LucideIcon } from 'lucide-react'

import { LEVEL_WORDS, formatNumber, type FactorLevel, type RiskFactor, type Weather } from '@/api/road-risk'
import { cn } from '@/lib/utils'

/**
 * Small building blocks of the road-risk screens (F4d).
 * Levels are always shown as a word with an icon, never by colour alone.
 */

const LEVEL_STYLE: Record<FactorLevel, { icon: LucideIcon; className: string }> = {
  high: { icon: TriangleAlert, className: 'bg-red-50 text-red-800 ring-red-200' },
  medium: { icon: CircleAlert, className: 'bg-amber-50 text-amber-900 ring-amber-200' },
  low: { icon: CircleMinus, className: 'bg-asphalt-50 text-asphalt-700 ring-asphalt-200' },
  missing: { icon: CircleHelp, className: 'bg-white text-asphalt-500 ring-asphalt-200' },
}

/** "High risk" / "Medium risk" / "Low risk" (or a factor level) with its icon. */
export function LevelBadge({ level, kind = 'risk', className }: { level: FactorLevel | null; kind?: 'risk' | 'factor'; className?: string }) {
  if (!level) return null
  const style = LEVEL_STYLE[level]
  const Icon = style.icon
  const word = LEVEL_WORDS[level]
  const text = kind === 'risk' && level !== 'missing' ? `${word} risk` : word
  return (
    <span className={cn('pill ring-1 ring-inset', style.className, className)}>
      <Icon className="size-3.5" aria-hidden />
      {text}
    </span>
  )
}

/**
 * Model and data dates for a road-risk screen. The TRIAL label and notice are no longer shown on screen
 * (team lead plan, decision TL-D2, 2026-11-10): the terms accepted after sign-in cover it, and downloads keep them.
 */
export function TrialNotice({ children }: { label?: string; notice?: string; children?: ReactNode }) {
  if (!children) return null
  return <div className="text-xs text-asphalt-500">{children}</div>
}

/** One-line explanation of what the levels mean for this project. */
export function LevelMeaning({ level }: { level: 1 | 2 | null }) {
  if (level === 2) {
    return (
      <p>
        Tested Chicago risk levels: <strong>high</strong> = the riskiest 1% of Chicago roads this week, <strong>medium</strong> = the next 9%,
        all others <strong>low</strong>. Updated every Monday.
      </p>
    )
  }
  if (level === 1) {
    return (
      <p>
        Risk factors only: there is no pothole history here, so roads are compared by their weather and road facts, not by a tested forecast. The
        level shown is the road's highest road-specific risk factor. Weather is the same for every road, so it is shown separately and does
        not set a road's level.
      </p>
    )
  }
  return null
}

const formatWeatherDay = (date: string) => new Date(`${date}T00:00:00`).toLocaleDateString(undefined, { dateStyle: 'medium' })
/** The weather counts only days before the "as of" day, so the newest weather day is the day before it. */
const dayBefore = (date: string) => {
  const d = new Date(`${date}T00:00:00`)
  d.setDate(d.getDate() - 1)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}
const isStale = (date: string) => (Date.now() - new Date(`${date}T00:00:00`).getTime()) / 86_400_000 > 3

const day = (date: string) => new Date(`${date}T00:00:00`).toLocaleDateString(undefined, { weekday: 'short', day: 'numeric' })
// Owner, 2026-11-16: US areas (Naperville, Chicago) read temperatures in °F and rain in inches;
// the forecast is stored in °C and mm, and freeze-thaw is still decided on 0 °C (= 32 °F).
const fahrenheit = (celsius: number) => Math.round((celsius * 9) / 5 + 32)
const temp = (value: number | null) => (value === null ? '–' : `${fahrenheit(value)}°F`)
const tempC = (value: number | null) => (value === null ? '–' : `${Math.round(value)}°C`)
const inches = (mm: number) => {
  const value = mm / 25.4
  return value > 0 && value < 0.05 ? '<0.1 in' : `${value.toFixed(1)} in`
}
const amount = (value: number | null) => (value === null ? '–' : inches(value))

/** The next 7 days from the National Weather Service, and the recent weather inputs. */
export function WeatherStrip({ weather }: { weather: Weather }) {
  const { outlook, recent } = weather
  return (
    <section aria-label="Weather" className="panel space-y-3 p-4">
      <h3 className="font-medium">Weather</h3>
      {outlook ? (
        <>
          <ol className="grid grid-cols-4 gap-2 text-center text-xs sm:grid-cols-7" aria-label="Next 7 days">
            {outlook.days.map((item) => {
              const freezeThaw = item.max_c !== null && item.min_c !== null && item.max_c > 0 && item.min_c < 0
              return (
                <li key={item.date} className={cn('rounded-lg border p-2', freezeThaw ? 'border-sky-300 bg-sky-50' : 'border-asphalt-100')}>
                  <p className="font-medium text-asphalt-800">{day(item.date)}</p>
                  <p className="font-medium text-asphalt-900">
                    {temp(item.max_c)} / {temp(item.min_c)}
                  </p>
                  <p className="text-[0.7rem] text-asphalt-500">
                    {tempC(item.max_c)} / {tempC(item.min_c)}
                  </p>
                  {freezeThaw && (
                    <p className="flex items-center justify-center gap-0.5 font-medium text-sky-800">
                      <Snowflake className="size-3" aria-hidden />
                      <Sun className="size-3" aria-hidden />
                      Freeze-thaw
                    </p>
                  )}
                  {(item.rain_mm ?? 0) > 0 && (
                    <p className="flex items-center justify-center gap-0.5">
                      <CloudRain className="size-3" aria-hidden />
                      {amount(item.rain_mm)}
                    </p>
                  )}
                  {(item.snow_mm ?? 0) > 0 && (
                    <p className="flex items-center justify-center gap-0.5">
                      <Snowflake className="size-3" aria-hidden />
                      {amount(item.snow_mm)}
                    </p>
                  )}
                </li>
              )
            })}
          </ol>
          <p className="text-sm text-asphalt-700">
            Next 7 days: {outlook.freeze_thaw_days} freeze-thaw day{outlook.freeze_thaw_days === 1 ? '' : 's'}, {outlook.frost_days} frost day
            {outlook.frost_days === 1 ? '' : 's'}, {outlook.heavy_rain_days} heavy-rain day{outlook.heavy_rain_days === 1 ? '' : 's'}, snow{' '}
            {inches(outlook.snow_mm)}.
          </p>
          <p className="text-xs text-asphalt-500">
            Each day shows the highest / lowest temperature in °F, with °C below. A freeze-thaw day goes above 32 °F (0 °C) and below 32 °F on the same
            day, which opens cracks in the road. Rain and snow are in inches.
          </p>
          <p className="text-xs text-asphalt-500">
            Source: National Weather Service ({outlook.source}), issued{' '}
            {new Date(outlook.issued_at).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })}. "–" means the forecast has no
            value for that day.
          </p>
        </>
      ) : (
        <p className="text-sm text-asphalt-500">The 7-day weather outlook is not available yet. It is fetched every morning.</p>
      )}
      {recent && (
        <div className="space-y-1 border-t border-asphalt-100 pt-3 text-sm">
          <p className="font-medium">Recent weather (up to {formatWeatherDay(recent.up_to ?? dayBefore(recent.as_of))})</p>
          {recent.estimated_from ? (
            <p className="text-xs text-asphalt-500">
              Days from {formatWeatherDay(recent.estimated_from)} are estimates (Open-Meteo.com, CC BY 4.0, or preliminary NOAA station data), not final weather
              station readings: the station files are a few days behind.
            </p>
          ) : (
            isStale(recent.up_to ?? dayBefore(recent.as_of)) && (
              <p className="text-xs text-asphalt-700">
                This weather is more than 3 days old: the weather service has not published newer station readings yet.
              </p>
            )
          )}
          <ul className="grid gap-1 sm:grid-cols-2">
            {recent.values.map((value) => (
              <li key={value.factor}>
                {value.label}: {value.value === null ? 'not known' : formatNumber(value.value)}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}

/** Risk factors in two groups: the ones that raise the risk, and background facts. */
export function FactorTable({ factors }: { factors: RiskFactor[] }) {
  const groups: [string, RiskFactor[]][] = [
    ['Risk factors', factors.filter((f) => f.kind === 'risk')],
    ['Background facts', factors.filter((f) => f.kind === 'background')],
  ]
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {groups.map(([title, items]) => (
        <section key={title} className="space-y-2">
          <h4 className="text-sm font-medium">{title}</h4>
          {items.length === 0 ? (
            <p className="text-sm text-asphalt-500">None recorded yet.</p>
          ) : (
            <ul className="space-y-1.5 text-sm">
              {items.map((factor) => (
                <li key={factor.factor} className="flex flex-wrap items-center justify-between gap-2">
                  <span>
                    {factor.label}: {factor.value === null ? 'not known' : formatNumber(factor.value)}
                  </span>
                  <LevelBadge level={factor.level} kind="factor" />
                </li>
              ))}
            </ul>
          )}
        </section>
      ))}
    </div>
  )
}
