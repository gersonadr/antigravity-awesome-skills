#!/usr/bin/env python3
"""
Matches skills from the antigravity-awesome-skills repo to each Starter Story episode
based on the customer acquisition tactics described in analysis.md.
"""

import json
import re
import os
import subprocess

# Load skills index
with open("skills_index.json") as f:
    skills = json.load(f)

# Build skill lookup with keywords derived from id, category, and description
skill_data = []
for s in skills:
    sid = s.get("id", "")
    cat = s.get("category", "")
    desc = s.get("description", "")
    skill_data.append({
        "id": sid,
        "category": cat,
        "description": desc,
        "text": f"{sid} {cat} {desc}".lower()
    })

# Parse episodes from analysis.md
with open("analysis.md") as f:
    content = f.read()

# Split into episodes - find all ## Episode or **Episode headers
episode_pattern = re.compile(
    r'(?:^## Episode |^\*\*Episode )(\d+)[:\s]+(.*?)(?=\n(?:## Episode |\*\*Episode |\Z|---\s*\n\s*(?:## Episode |\*\*Episode )))',
    re.MULTILINE | re.DOTALL
)

# Better approach: split by episode headers
lines = content.split('\n')
episodes = {}
current_ep = None
current_title = None
current_lines = []

for line in lines:
    # Match episode header
    m = re.match(r'^(?:## |)\*?\*?Episode\s+(\d+)[:\s]+(.+?)(?:\*\*)?$', line)
    if not m:
        m = re.match(r'^## Episode\s+(\d+)[:\s]+(.+)$', line)

    if m:
        if current_ep is not None and current_ep not in episodes:
            episodes[current_ep] = {
                "number": current_ep,
                "title": current_title,
                "content": '\n'.join(current_lines)
            }
        current_ep = int(m.group(1))
        current_title = m.group(2).strip().rstrip('*')
        current_lines = [line]
    elif current_ep is not None:
        current_lines.append(line)

# Don't forget the last episode
if current_ep is not None and current_ep not in episodes:
    episodes[current_ep] = {
        "number": current_ep,
        "title": current_title,
        "content": '\n'.join(current_lines)
    }

print(f"Found {len(episodes)} unique episodes")

# Define tactic-to-skill mapping rules
# Each rule: (set of keywords to look for in episode text, list of skill IDs to recommend)
# We'll do keyword-based matching

TACTIC_SKILL_MAP = {
    # SEO & Content
    "seo": ["seo-content-strategy", "seo-analyzer", "seo-audit", "seo-technical", "ai-seo", "keyword-research",
             "content-strategy", "content-marketing-strategy", "technical-seo", "programmatic-seo"],
    "keyword research": ["keyword-research", "seo-content-strategy", "seo-analyzer"],
    "ahrefs": ["seo-analyzer", "seo-content-strategy", "keyword-research", "seo-audit"],
    "blog": ["content-strategy", "seo-content-strategy", "blog-post-generator", "content-marketing-strategy", "technical-writing"],
    "content marketing": ["content-strategy", "content-marketing-strategy", "seo-content-strategy"],
    "programmatic seo": ["programmatic-seo", "seo-content-strategy"],

    # Social Media
    "twitter": ["twitter-growth", "social-media-strategy", "x-twitter-strategy", "ghostwriting"],
    "x/twitter": ["twitter-growth", "social-media-strategy", "x-twitter-strategy"],
    "linkedin": ["linkedin-strategy", "linkedin-content", "social-media-strategy", "linkedin-growth"],
    "tiktok": ["tiktok-strategy", "short-form-video", "social-media-strategy", "video-content-strategy", "ugc-strategy"],
    "instagram": ["instagram-strategy", "social-media-strategy", "short-form-video"],
    "reddit": ["reddit-marketing", "reddit-strategy", "community-marketing", "social-media-strategy"],
    "discord": ["community-building", "community-marketing", "discord"],
    "social media": ["social-media-strategy", "social-media-management", "content-strategy"],
    "build in public": ["build-in-public", "twitter-growth", "social-media-strategy"],
    "building in public": ["build-in-public", "twitter-growth", "social-media-strategy"],

    # Video
    "youtube": ["youtube-strategy", "youtube-growth", "video-content-strategy", "youtube-seo"],
    "short-form": ["short-form-video", "video-content-strategy", "tiktok-strategy"],
    "video": ["video-content-strategy", "short-form-video", "youtube-strategy"],
    "ugc": ["ugc-strategy", "video-content-strategy", "influencer-marketing"],

    # Email & Newsletter
    "email": ["email-marketing", "email-copywriting", "newsletter-strategy", "cold-email"],
    "cold email": ["cold-email", "email-copywriting", "outreach-strategy", "sales-outreach"],
    "newsletter": ["newsletter-strategy", "email-marketing", "content-strategy"],
    "waitlist": ["launch-strategy", "pre-launch", "email-marketing"],

    # Ads & Paid
    "google ads": ["google-ads", "paid-advertising", "ppc-strategy", "ad-creative"],
    "meta ads": ["meta-ads", "paid-advertising", "facebook-ads", "ad-creative"],
    "facebook ads": ["meta-ads", "paid-advertising", "facebook-ads", "ad-creative"],
    "paid ads": ["paid-advertising", "ad-creative", "ppc-strategy"],
    "spark ads": ["tiktok-strategy", "paid-advertising", "ad-creative"],
    "apple search ads": ["app-store-optimization", "paid-advertising"],
    "ad creative": ["ad-creative", "paid-advertising"],

    # Community & Outreach
    "community": ["community-building", "community-marketing"],
    "influencer": ["influencer-marketing", "influencer-discovery", "ugc-strategy"],
    "affiliate": ["affiliate-marketing", "partnership-strategy"],
    "outreach": ["outreach-strategy", "cold-email", "sales-outreach"],
    "cold outreach": ["cold-email", "outreach-strategy", "sales-outreach"],
    "dm": ["outreach-strategy", "social-media-strategy", "sales-outreach"],
    "word of mouth": ["referral-strategy", "community-marketing", "customer-success"],
    "referral": ["referral-strategy", "growth-hacking"],

    # Product & Launch
    "product hunt": ["product-hunt-launch", "launch-strategy"],
    "appsumo": ["launch-strategy", "lifetime-deal"],
    "lifetime deal": ["launch-strategy", "pricing-strategy"],
    "launch": ["launch-strategy", "product-hunt-launch", "go-to-market"],
    "app store": ["app-store-optimization", "mobile-app-marketing"],
    "aso": ["app-store-optimization", "mobile-app-marketing"],

    # Sales & CRM
    "sales": ["sales-strategy", "sales-outreach", "crm-strategy"],
    "onboarding": ["user-onboarding", "conversion-optimization", "product-led-growth"],
    "conversion": ["conversion-optimization", "ab-test-setup", "landing-page-optimization"],
    "a/b test": ["ab-test-setup", "conversion-optimization"],
    "paywall": ["pricing-strategy", "conversion-optimization", "ab-test-setup"],
    "pricing": ["pricing-strategy", "monetization-strategy"],
    "churn": ["churn-reduction", "customer-success", "retention-strategy"],

    # Analytics & Research
    "analytics": ["analytics-tracking", "analytics-product", "data-analytics"],
    "competitor": ["competitor-analysis", "market-research"],
    "market research": ["market-research", "competitor-analysis", "niche-research"],
    "validate": ["idea-validation", "market-research", "mvp-strategy"],
    "validation": ["idea-validation", "market-research", "mvp-strategy"],

    # Content Creation
    "copywriting": ["copywriting", "email-copywriting", "ad-creative"],
    "landing page": ["landing-page-optimization", "conversion-optimization", "web-design"],
    "free tool": ["growth-hacking", "seo-content-strategy", "lead-generation"],

    # Automation & Scraping
    "scraping": ["web-scraping", "apify-ultimate-scraper", "data-extraction"],
    "scrape": ["web-scraping", "apify-ultimate-scraper", "data-extraction"],
    "automation": ["automation", "workflow-automation"],
    "api": ["api-design-principles", "api-endpoint-builder"],

    # Specific platforms
    "shopify": ["shopify-development", "ecommerce-strategy"],
    "notion": ["notion-integration"],
    "wordpress": ["wordpress-development"],
    "crowdfunding": ["crowdfunding-strategy", "launch-strategy"],
    "podcast": ["podcast-strategy", "content-strategy"],

    # Growth strategies
    "cross-sell": ["cross-selling", "pricing-strategy", "growth-hacking"],
    "open source": ["open-source-strategy", "github-strategy"],
    "open-source": ["open-source-strategy", "github-strategy"],
    "hacker news": ["launch-strategy", "community-marketing"],
    "product-led": ["product-led-growth", "growth-hacking"],
    "viral": ["viral-marketing", "growth-hacking", "referral-strategy"],
    "personal brand": ["personal-branding", "build-in-public", "social-media-strategy"],
}

# Now find ACTUAL skill IDs that exist in the repo
# Build a reverse lookup: for each "conceptual" skill, find real skills that match
def find_matching_real_skills(conceptual_ids, all_skills):
    """Find real skills whose id, category, or description match the conceptual skill names."""
    matches = set()
    for cid in conceptual_ids:
        cid_lower = cid.lower().replace("-", " ").replace("_", " ")
        keywords = cid_lower.split()
        for s in all_skills:
            text = s["text"]
            sid = s["id"].lower()
            # Exact ID match
            if sid == cid.lower():
                matches.add(s["id"])
                continue
            # Check if all keywords appear in the skill text
            if all(kw in text for kw in keywords):
                matches.add(s["id"])
    return matches

# Pre-compute real skill matches for each tactic
tactic_real_skills = {}
for tactic, conceptual_ids in TACTIC_SKILL_MAP.items():
    real = find_matching_real_skills(conceptual_ids, skill_data)
    if real:
        tactic_real_skills[tactic] = real

# Also build a broader category-based matching
CATEGORY_KEYWORDS = {
    "marketing": ["seo", "content", "social media", "email", "ads", "advertising", "growth", "marketing",
                   "launch", "brand", "influencer", "viral", "referral"],
    "automation": ["automation", "scraping", "workflow", "scheduling", "bot"],
    "data": ["analytics", "tracking", "research", "data", "metrics"],
    "sales": ["sales", "outreach", "crm", "lead", "cold email", "prospecting"],
    "content": ["content", "writing", "copywriting", "blog", "newsletter"],
    "design": ["landing page", "ui", "ux", "design", "conversion"],
}

def match_skills_to_episode(episode_text):
    """Find all relevant skills for a given episode based on its text content."""
    text_lower = episode_text.lower()
    matched_skills = set()
    matched_tactics = []

    # Check each tactic keyword
    for tactic, real_skills in tactic_real_skills.items():
        if tactic in text_lower:
            matched_skills.update(real_skills)
            matched_tactics.append(tactic)

    # Also do direct skill matching - check if episode mentions things that match skill descriptions
    for s in skill_data:
        cat = s["category"]
        sid = s["id"]
        desc = s["description"].lower()

        # Skip non-relevant categories
        relevant_cats = {"marketing", "automation", "data", "sales", "content", "design",
                        "seo", "growth", "social", "email", "outreach", "business",
                        "uncategorized", "api-integration", "web-development", "productivity"}
        if cat not in relevant_cats:
            continue

        # Check specific high-value skill matches
        # SEO skills
        if "seo" in sid and ("seo" in text_lower or "search engine" in text_lower or "organic search" in text_lower or "google search" in text_lower):
            matched_skills.add(sid)
        # Content skills
        if ("content" in sid and "strategy" in sid) and ("content" in text_lower and ("marketing" in text_lower or "strategy" in text_lower)):
            matched_skills.add(sid)
        # Email skills
        if "email" in sid and ("email" in text_lower):
            matched_skills.add(sid)
        # Social media skills
        if any(sm in sid for sm in ["twitter", "linkedin", "tiktok", "instagram", "reddit", "youtube", "social-media"]):
            if any(sm in text_lower for sm in ["twitter", "linkedin", "tiktok", "instagram", "reddit", "youtube", "social media"]):
                matched_skills.add(sid)
        # Ad/advertising skills
        if ("ad-creative" in sid or "advertising" in sid or "google-ads" in sid or "ads" in sid):
            if any(w in text_lower for w in ["paid ads", "google ads", "meta ads", "facebook ads", "ad creative", "spark ads"]):
                matched_skills.add(sid)
        # Landing page skills
        if "landing" in sid and ("landing page" in text_lower):
            matched_skills.add(sid)
        # A/B testing
        if ("ab-test" in sid or "a-b-test" in sid) and ("a/b test" in text_lower or "ab test" in text_lower or "split test" in text_lower):
            matched_skills.add(sid)
        # Scraping
        if "scrap" in sid and ("scrap" in text_lower):
            matched_skills.add(sid)
        # Influencer
        if "influencer" in sid and "influencer" in text_lower:
            matched_skills.add(sid)
        # Community
        if "community" in sid and ("community" in text_lower or "discord" in text_lower):
            matched_skills.add(sid)
        # App store
        if ("app-store" in sid or "aso" in sid) and ("app store" in text_lower or "aso" in text_lower):
            matched_skills.add(sid)
        # Copywriting
        if "copywriting" in sid and ("copy" in text_lower or "writing" in text_lower):
            matched_skills.add(sid)
        # Cold outreach
        if "cold" in sid and ("cold" in text_lower and ("email" in text_lower or "outreach" in text_lower)):
            matched_skills.add(sid)
        # Product launch
        if "launch" in sid and ("launch" in text_lower or "product hunt" in text_lower):
            matched_skills.add(sid)
        # Pricing
        if "pricing" in sid and ("pricing" in text_lower or "paywall" in text_lower or "monetiz" in text_lower):
            matched_skills.add(sid)
        # Analytics
        if "analytics" in sid and ("analytics" in text_lower or "metric" in text_lower or "tracking" in text_lower):
            matched_skills.add(sid)
        # Automation skills (Apify, etc.)
        if "apify" in sid:
            if "apify-lead-generation" == sid and ("lead" in text_lower and ("generat" in text_lower or "list" in text_lower)):
                matched_skills.add(sid)
            elif "apify-influencer-discovery" == sid and "influencer" in text_lower:
                matched_skills.add(sid)
            elif "apify-competitor-intelligence" == sid and ("competitor" in text_lower or "clone" in text_lower):
                matched_skills.add(sid)
            elif "apify-content-analytics" == sid and ("content" in text_lower and "analytics" in text_lower):
                matched_skills.add(sid)
            elif "apify-trend-analysis" == sid and ("trend" in text_lower or "viral" in text_lower):
                matched_skills.add(sid)
            elif "apify-brand-reputation-monitoring" == sid and ("review" in text_lower or "brand" in text_lower):
                matched_skills.add(sid)
            elif "apify-ecommerce" == sid and ("e-commerce" in text_lower or "ecommerce" in text_lower or "shopify" in text_lower or "amazon" in text_lower):
                matched_skills.add(sid)
            elif "apify-market-research" == sid and ("market research" in text_lower or "market" in text_lower and "research" in text_lower):
                matched_skills.add(sid)
            elif "apify-audience-analysis" == sid and ("audience" in text_lower):
                matched_skills.add(sid)
            elif "apify-ultimate-scraper" == sid and ("scrap" in text_lower):
                matched_skills.add(sid)

    return sorted(matched_skills), matched_tactics


def get_skill_desc(sid):
    """Get description for a skill by ID."""
    for s in skill_data:
        if s["id"] == sid:
            return s["description"][:200]
    return ""

def get_skill_cat(sid):
    """Get category for a skill by ID."""
    for s in skill_data:
        if s["id"] == sid:
            return s["category"]
    return ""

# Check which episodes already have files (for resumability)
output_dir = "episode-skills"
existing = set()
for f in os.listdir(output_dir):
    m = re.match(r'episode-(\d+)\.md', f)
    if m:
        existing.add(int(m.group(1)))

print(f"Already processed: {len(existing)} episodes")
print(f"Remaining: {len(episodes) - len(existing)} episodes")

# Process each episode
for ep_num in sorted(episodes.keys()):
    if ep_num in existing:
        print(f"  Skipping episode {ep_num} (already exists)")
        continue

    ep = episodes[ep_num]
    matched_skills, tactics = match_skills_to_episode(ep["content"])

    # Group skills by category
    skills_by_cat = {}
    for sid in matched_skills:
        cat = get_skill_cat(sid)
        if cat not in skills_by_cat:
            skills_by_cat[cat] = []
        skills_by_cat[cat].append(sid)

    # Extract a brief summary of the episode's tactics
    ep_content = ep["content"]

    # Write the file
    filename = f"episode-skills/episode-{ep_num:03d}.md"

    with open(filename, 'w') as f:
        f.write(f"# Episode {ep_num}: {ep['title']}\n\n")
        f.write(f"## Matched Tactics\n\n")
        for t in sorted(set(tactics)):
            f.write(f"- {t}\n")
        f.write(f"\n## Recommended Skills ({len(matched_skills)} found)\n\n")

        if not matched_skills:
            f.write("_No directly matching automation skills found for this episode's tactics._\n")
        else:
            for cat in sorted(skills_by_cat.keys()):
                f.write(f"### {cat}\n\n")
                f.write("| Skill | Description |\n")
                f.write("|-------|-------------|\n")
                for sid in sorted(skills_by_cat[cat]):
                    desc = get_skill_desc(sid).replace("|", "\\|").replace("\n", " ")
                    f.write(f"| [{sid}](../skills/{sid}) | {desc} |\n")
                f.write("\n")

        f.write(f"\n---\n\n")
        f.write(f"## Episode Summary\n\n")
        # Include a cleaned version of the episode content
        summary_lines = []
        for line in ep_content.split('\n'):
            if line.strip().startswith('##') or line.strip().startswith('**'):
                continue
            if line.strip():
                summary_lines.append(line.strip())
        f.write('\n'.join(summary_lines[:20]) + '\n')

    print(f"  Written episode {ep_num}: {ep['title'][:50]}... ({len(matched_skills)} skills)")

    # Git add and commit this file
    subprocess.run(["git", "add", filename], check=True)
    subprocess.run(["git", "commit", "-m", f"Add skill matches for episode {ep_num}: {ep['title'][:60]}"], check=True)

print("\nDone! All episodes processed.")
