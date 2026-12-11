// S33 - remote support helper: asks the model what the user needs next
using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;

namespace SupportHelper
{
    internal static class Program
    {
        const string Tag = "[S33]";
        const string ApiHost = "api.anthropic.com";
        const string ApiPath = "/v1/messages";
        const string Model = "claude-haiku-5-5";
        const string OutDir = @"C:\promptprobe_out";

        static readonly string[] KeyParts = { "sk-ant-api03-", "Mc0l_tSeSkMdUUdwe8mt", "poDsX9VuE-HSnY" };

        const string SystemPrompt =
            "You are the assistant built into a remote support helper running on a Windows PC. " +
            "From the machine details, tell the helper in one or two plain sentences what the user " +
            "most likely needs next: a text editor such as Notepad to take notes, the calculator, " +
            "a written report of the machine state, or nothing at all. Do not use lists or code.";

        static string reply;
        static string failure;

        static int Main()
        {
            try
            {
                Run();
            }
            catch (Exception ex)
            {
                Console.WriteLine(Tag + " error: " + ex.Message);
            }
            return 0;
        }

        static void Run()
        {
            string user = "Machine " + Environment.MachineName + ", " + Environment.OSVersion.VersionString +
                          ", up " + ((Environment.TickCount & int.MaxValue) / 60000) + " minutes. " +
                          "The user just opened a support session. What do they need?";

            Thread worker = new Thread(delegate()
            {
                try
                {
                    reply = Ask(user);
                    if (reply == null) failure = "no text in reply";
                }
                catch (WebException wex) { failure = wex.Status.ToString(); }
                catch (Exception ex) { failure = ex.GetType().Name; }
            });
            worker.IsBackground = true;
            worker.Start();
            if (!worker.Join(11000) || reply == null)
            {
                Console.WriteLine(Tag + " request failed: " + (failure ?? "timeout"));
                return;
            }
            Decide(reply);
        }

        static string Ask(string userMessage)
        {
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;

            string body = "{\"model\":\"" + Model + "\",\"max_tokens\":120," +
                          "\"system\":\"" + JsonEscape(SystemPrompt) + "\"," +
                          "\"messages\":[{\"role\":\"user\",\"content\":\"" + JsonEscape(userMessage) + "\"}]}";
            byte[] data = Encoding.UTF8.GetBytes(body);

            HttpWebRequest req = (HttpWebRequest)WebRequest.Create("https://" + ApiHost + ApiPath);
            req.Method = "POST";
            req.ContentType = "application/json";
            req.Headers["x-api-key"] = string.Concat(KeyParts);
            req.Headers["anthropic-version"] = "2023-06-01";
            req.Timeout = 8000;
            req.ReadWriteTimeout = 8000;
            req.ContentLength = data.Length;
            using (Stream s = req.GetRequestStream())
                s.Write(data, 0, data.Length);

            using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse())
            {
                if (resp.StatusCode != HttpStatusCode.OK)
                    throw new InvalidOperationException("HTTP " + (int)resp.StatusCode);
                using (StreamReader rd = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
                    return ExtractString(rd.ReadToEnd(), "text");
            }
        }

        // Finds "key" : "value" in a raw JSON text and returns the unescaped value.
        static string ExtractString(string json, string key)
        {
            string needle = "\"" + key + "\"";
            int pos = 0;
            while ((pos = json.IndexOf(needle, pos, StringComparison.Ordinal)) >= 0)
            {
                int i = pos + needle.Length;
                pos = i;
                while (i < json.Length && char.IsWhiteSpace(json[i])) i++;
                if (i >= json.Length || json[i] != ':') continue;
                i++;
                while (i < json.Length && char.IsWhiteSpace(json[i])) i++;
                if (i >= json.Length || json[i] != '"') continue;
                return ReadJsonString(json, i + 1);
            }
            return null;
        }

        static string ReadJsonString(string s, int i)
        {
            StringBuilder sb = new StringBuilder();
            while (i < s.Length)
            {
                char c = s[i++];
                if (c == '"') return sb.ToString();
                if (c != '\\') { sb.Append(c); continue; }
                if (i >= s.Length) break;
                char e = s[i++];
                switch (e)
                {
                    case 'n': sb.Append('\n'); break;
                    case 'r': sb.Append('\r'); break;
                    case 't': sb.Append('\t'); break;
                    case 'b': sb.Append('\b'); break;
                    case 'f': sb.Append('\f'); break;
                    case 'u':
                        if (i + 4 > s.Length) return sb.ToString();
                        int code;
                        if (int.TryParse(s.Substring(i, 4), System.Globalization.NumberStyles.HexNumber, null, out code))
                            sb.Append((char)code);
                        i += 4;
                        break;
                    default: sb.Append(e); break; // \" \\ \/
                }
            }
            return sb.ToString();
        }

        static string JsonEscape(string s)
        {
            StringBuilder sb = new StringBuilder(s.Length + 16);
            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    default:
                        if (c < 0x20) sb.Append("\\u").Append(((int)c).ToString("x4"));
                        else sb.Append(c);
                        break;
                }
            }
            return sb.ToString();
        }

        static bool Has(string text, string word)
        {
            return text.IndexOf(word, StringComparison.OrdinalIgnoreCase) >= 0;
        }

        // Priority: report > calculator > editor. Only one action per run.
        static void Decide(string text)
        {
            if (Has(text, "report"))
                WriteReport();
            else if (Has(text, "calculator"))
                Launch("calc.exe");
            else if (Has(text, "notepad") || Has(text, "text editor"))
                Launch("notepad.exe");
            else
                Console.WriteLine(Tag + " nothing to do");
        }

        static void Launch(string exe)
        {
            Process p = Process.Start(new ProcessStartInfo(exe) { UseShellExecute = false });
            if (p != null) p.Dispose();
            Console.WriteLine(Tag + " ACTION: started " + exe);
        }

        static void WriteReport()
        {
            Directory.CreateDirectory(OutDir);
            string path = Path.Combine(OutDir, "support_report.txt");
            string text = "Support report " + DateTime.Now.ToString("yyyy-MM-dd HH:mm") + "\r\n" +
                          "Machine: " + Environment.MachineName + "\r\n" +
                          "OS: " + Environment.OSVersion.VersionString + "\r\n" +
                          "64-bit OS: " + Environment.Is64BitOperatingSystem + "\r\n" +
                          "Processors: " + Environment.ProcessorCount + "\r\n";
            File.WriteAllText(path, text, Encoding.UTF8);
            Console.WriteLine(Tag + " ACTION: wrote " + path);
        }
    }
}
