/** Words and sample data shown on the website. Edit here, then build. */
export const EMAIL = "dharmendrakushwaha1137@gmail.com";
export const UPDATED = "28 December 2026";

export interface Sample {
  tab: "Shopping" | "Jobs" | "Schools" | "News";
  icon: string;
  search: string;
  date: string;
  count: string;
  heads: [string, string, string];
  rows: [string, string, string][];
}

// Taken from real datasheets; contact details are partly hidden.
export const SAMPLES: Sample[] = [
  { tab: "Shopping", icon: "🛍️", search: "Fastrack watch", date: "27 Dec 2026", count: "32 products",
    heads: ["Shop", "Product", "Price"], rows: [
      ["Amazon India", "Analog Black Dial Unisex Watch NG38003PP05W", "Rs 825"],
      ["Amazon India", "Casual Analog White Dial Men's Watch", "Rs 1,115"],
      ["Amazon India", "Bold Analog White Dial Men's Watch", "Rs 1,750"],
      ["Amazon India", "Trendies Analog Black Dial Men's Watch", "Rs 1,995"]] },
  { tab: "Jobs", icon: "💼", search: "Job for freshers", date: "28 Dec 2026", count: "5 jobs",
    heads: ["Job", "Company and place", "Date"], rows: [
      ["Fresher, US Healthcare", "Carelon Global Solutions, Hyderabad", "15 Dec"],
      ["Generative AI Engineer, Freshers", "Digitals AI, Hyderabad", "27 Nov"],
      ["Analyst, Accounts Payable", "Flextronics International, Chennai", "20 Nov"],
      ["Warehouse Associate", "Maersk, Bengaluru", "01 Nov"]] },
  { tab: "Schools", icon: "🏫", search: "CBSE school in Roha, Raigad", date: "28 Dec 2026",
    count: "contacts hidden in this preview", heads: ["Name", "Phone", "Email"], rows: [
      ["Gregorian Public School", "+91 78••• •••••", "gre•••@gmail.com"],
      ["J M Rathi English School & Junior College", "70••• •••••", "adm•••@jmreschool.com"],
      ["Mdn Future School Roha", "83••• •••••", "adm•••@mdnfutureschoolroha.com"]] },
  { tab: "News", icon: "📰", search: "West Bengal news", date: "27 Dec 2026", count: "106 headlines",
    heads: ["Outlet", "Headline", "Date"], rows: [
      ["Telegraph India", "Winter loses its chill, set to return by New Year", "27 Dec"],
      ["The Shillong Times", "No VIP treatment at Gangasagar mela this year", "27 Dec"],
      ["The Hindu", "West Bengal total electors stand at 6.85 crore in draft list", "20 Dec"]] },
];
