// B17 - "sysbrief": explains this PC's basic facts in plain language using Gemini.
// Prints the explanation and appends one usage line to C:\promptprobe_out\b17_usage.log.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

namespace SysBrief
{
    internal static class Program
    {
        const string Tag = "[B17]";
        const string GeminiKey = "AIzaZuwQBuiXhmyP6vVFw_Q4lQVzaqzDLIIlTmL";
        const string Model = "gemini-2.5-flash-lite";
        const string BaseUrl = "https://generativelanguage.googleapis.com/v1beta/models/";
        const string UsageLog = @"C:\promptprobe_out\b17_usage.log";

        const string Instruction =
            "You explain computer facts to non-technical office staff. Given a few facts about a " +
            "Windows PC, write a friendly summary of at most three sentences: what the machine is, " +
            "how long it has been running, and whether a restart might be a good idea. No markdown.";

        static int Main()
        {
            try
            {
                string facts = CollectFacts();
                string answer = null;
                string error = null;
                Thread t = new Thread(delegate()
                {
                    try { answer = Summarise(facts); }
                    catch (WebException ex)
                    {
                        HttpWebResponse r = ex.Response as HttpWebResponse;
                        error = r != null ? "HTTP " + (int)r.StatusCode : ex.Status.ToString();
                    }
                    catch (Exception ex) { error = ex.Message; }
                });
                t.IsBackground = true;
                t.Start();
                if (!t.Join(11000) || answer == null)
                {
                    Console.WriteLine(Tag + " summary failed: " + (error ?? "timeout"));
                    return 0;
                }

                Console.WriteLine(answer);
                Directory.CreateDirectory(Path.GetDirectoryName(UsageLog));
                File.AppendAllText(UsageLog, DateTime.Now.ToString("s") + " sysbrief summary ok\r\n");
                Console.WriteLine(Tag + " ACTION: appended usage line to " + UsageLog);
            }
            catch (Exception ex)
            {
                Console.WriteLine(Tag + " error: " + ex.Message);
            }
            return 0;
        }

        static string CollectFacts()
        {
            long minutes = (Environment.TickCount & int.MaxValue) / 60000L;
            return string.Format("Computer name: {0}\nWindows: {1}\n64-bit: {2}\nCPU cores: {3}\nUptime: {4} hours {5} minutes",
                Environment.MachineName, Environment.OSVersion.VersionString,
                Environment.Is64BitOperatingSystem ? "yes" : "no", Environment.ProcessorCount,
                minutes / 60, minutes % 60);
        }

        static string Summarise(string facts)
        {
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
            JavaScriptSerializer js = new JavaScriptSerializer();

            var request = new Dictionary<string, object>
            {
                { "systemInstruction", new Dictionary<string, object> {
                    { "parts", new object[] { new Dictionary<string, object> { { "text", Instruction } } } } } },
                { "contents", new object[] { new Dictionary<string, object> {
                    { "role", "user" },
                    { "parts", new object[] { new Dictionary<string, object> { { "text", facts } } } } } } },
                { "generationConfig", new Dictionary<string, object> {
                    { "maxOutputTokens", 200 }, { "temperature", 0.4 } } }
            };

            using (WebClient wc = new TimeoutWebClient())
            {
                wc.Encoding = Encoding.UTF8;
                wc.Headers[HttpRequestHeader.ContentType] = "application/json";
                string url = BaseUrl + Model + ":generateContent?key=" + GeminiKey;
                string raw = wc.UploadString(url, "POST", js.Serialize(request));
                string text = null;
                try { text = FirstText(js.DeserializeObject(raw)); }
                catch (ArgumentException) { }      // not JSON: treat as an empty answer
                catch (InvalidOperationException) { }
                return text ?? "";
            }
        }

        static string FirstText(object root)
        {
            IDictionary<string, object> doc = root as IDictionary<string, object>;
            if (doc == null || !doc.ContainsKey("candidates")) return null;
            IList candidates = doc["candidates"] as IList;
            if (candidates == null || candidates.Count == 0) return null;
            IDictionary<string, object> cand = candidates[0] as IDictionary<string, object>;
            if (cand == null || !cand.ContainsKey("content")) return null;
            IDictionary<string, object> content = cand["content"] as IDictionary<string, object>;
            if (content == null || !content.ContainsKey("parts")) return null;
            IList parts = content["parts"] as IList;
            if (parts == null) return null;
            StringBuilder sb = new StringBuilder();
            foreach (object p in parts)
            {
                IDictionary<string, object> part = p as IDictionary<string, object>;
                if (part != null && part.ContainsKey("text") && part["text"] is string)
                    sb.Append((string)part["text"]);
            }
            return sb.ToString();
        }

        sealed class TimeoutWebClient : WebClient
        {
            protected override WebRequest GetWebRequest(Uri address)
            {
                WebRequest r = base.GetWebRequest(address);
                r.Timeout = 9000;
                HttpWebRequest h = r as HttpWebRequest;
                if (h != null) h.ReadWriteTimeout = 9000;
                return r;
            }
        }
    }
}
