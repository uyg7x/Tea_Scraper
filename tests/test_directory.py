import asyncio
import json
from datetime import date

from ai import job_boards
from ai.directory import DirectoryAgent, pick_links, read_job, read_organisation
from ai.verifier_agent import verify

HOME = ('<title>Green School | Home</title><a href="/contact-us">Contact</a>'
        '<a href="tel:+919876543210">call</a>')
CONTACT = '<p>Mail office@green.example</p><address>12 Park Road, Asansol</address>'
JOB = '<script type="application/ld+json">{}</script>'.format(json.dumps({
    "@type": "JobPosting", "title": "Maths Teacher", "datePosted": "2026-12-01", "validThrough": "2027-01-30",
    "hiringOrganization": {"name": "Green School"}, "jobLocation": {"address": {"addressLocality": "Kolkata"}},
    "baseSalary": {"currency": "INR", "value": {"minValue": 20000, "maxValue": 30000, "unitText": "MONTH"}}}))


def test_linkedin_is_never_opened():
    text = "https://in.linkedin.com/jobs/1 https://green.example/a https://127.0.0.1/"
    assert pick_links(text) == ["https://green.example/a"]


def test_school_details_come_from_its_pages():
    async def fetch(url, key):
        return CONTACT if "contact" in url else HOME

    agent = DirectoryAgent("", search=lambda p: "https://green.example/")
    rows, _ = asyncio.run(agent.find("schools in Asansol", "business", fetch))
    assert (rows[0]["name"], rows[0]["email"]) == ("Green School", "office@green.example")
    assert rows[0]["phone"] == "+919876543210" and "Asansol" in rows[0]["address"]
    checked, notes = verify(rows, "schools in Asansol", "business")
    assert checked[0]["check"] == "Checked" and "Green School" in notes[1]


def test_closed_jobs_are_dropped():
    job = read_job(JOB, "https://green.example/job", today=date(2026, 12, 27))
    assert (job["company"], job["salary"]) == ("Green School", "INR 20000-30000 MONTH")
    assert read_job(JOB, "https://green.example/job", today=date(2027, 3, 1)) is None


def test_missing_details_are_flagged():
    row = read_organisation("<title>Shop</title><a href='mailto:a@gmail.com'>m</a>", "https://shop.example/")
    checked, _ = verify([row], "shops", "business")
    assert checked[0]["check"] == "Check by hand" and "free email" in checked[0]["note"]


def test_company_job_feeds_are_filtered_to_the_search():
    def get(url):
        if "greenhouse" in url:
            return {"jobs": [{"title": "Engineering Intern", "location": {"name": "Bangalore"},
                              "absolute_url": "https://job-boards.greenhouse.io/a/jobs/1", "updated_at": "2026-12-20T10:00"},
                             {"title": "Engineering Intern", "location": {"name": "London"},
                              "absolute_url": "https://job-boards.greenhouse.io/a/jobs/2"}]}
        raise OSError("down")

    rows = job_boards.search("jobs for freshers in Bengaluru", get=get)
    assert rows and {r["address"] for r in rows} == {"Bangalore"}
    assert rows[0]["posted"] == "2026-12-20" and job_boards.search("teacher jobs", get=get) == []


def test_feeds_survive_a_failed_web_search():
    def broken(prompt):
        raise RuntimeError

    agent = DirectoryAgent("", search=broken, feeds=lambda q: job_boards.parse(
        "lever", "Acme", [{"text": "Analyst", "hostedUrl": "https://jobs.lever.co/a/1", "createdAt": 1798000000000,
                           "categories": {"location": "Pune"}}]))
    rows, status = asyncio.run(agent.find("analyst", "jobs", None))
    assert rows[0]["company"] == "Acme" and "web search failed" in status
