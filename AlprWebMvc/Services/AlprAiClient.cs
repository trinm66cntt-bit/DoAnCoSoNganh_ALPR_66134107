using System.Net.Http.Headers;
using System.Text.Json;
using AlprWebMvc.Models;

namespace AlprWebMvc.Services;

public class AlprAiClient
{
    private readonly HttpClient _http;

    public AlprAiClient(HttpClient http)
    {
        _http = http;
    }

    public async Task<bool> CheckHealthAsync(CancellationToken ct = default)
    {
        try
        {
            using var healthCts = CancellationTokenSource.CreateLinkedTokenSource(ct);
            healthCts.CancelAfter(TimeSpan.FromSeconds(3));
            using var resp = await _http.GetAsync("/health", healthCts.Token);
            return resp.IsSuccessStatusCode;
        }
        catch
        {
            return false;
        }
    }

    public async Task<AiRecognizeResponse> RecognizeAsync(
        Stream fileStream,
        string fileName,
        string contentType,
        string gateCode,
        byte direction,
        bool enablePreprocess,
        bool enableFsm,
        IEnumerable<string> activePlates,
        CancellationToken ct = default)
    {
        using var form = new MultipartFormDataContent();
        var streamContent = new StreamContent(fileStream);
        streamContent.Headers.ContentType = new MediaTypeHeaderValue(
            string.IsNullOrWhiteSpace(contentType) ? "image/jpeg" : contentType);
        form.Add(streamContent, "file", string.IsNullOrWhiteSpace(fileName) ? "upload.jpg" : fileName);
        form.Add(new StringContent(gateCode), "gate_code");
        form.Add(new StringContent(direction.ToString()), "direction");
        form.Add(new StringContent(enablePreprocess ? "true" : "false"), "enable_preprocess");
        form.Add(new StringContent(enableFsm ? "true" : "false"), "enable_fsm");
        form.Add(new StringContent(JsonSerializer.Serialize(activePlates)), "active_plates_json");

        using var resp = await _http.PostAsync("/api/v1/recognize", form, ct);
        var json = await resp.Content.ReadAsStringAsync(ct);
        if (!resp.IsSuccessStatusCode)
        {
            throw new InvalidOperationException($"Python AI Service HTTP {(int)resp.StatusCode}: {json}");
        }

        return JsonSerializer.Deserialize<AiRecognizeResponse>(json)
               ?? throw new InvalidOperationException("Khong doc duoc phan hoi JSON tu Python AI Service.");
    }

    public async Task<AiVideoRecognizeResponse> RecognizeVideoAsync(
        Stream fileStream,
        string fileName,
        string contentType,
        string gateCode,
        byte direction,
        bool enablePreprocess,
        bool enableFsm,
        IEnumerable<string> activePlates,
        CancellationToken ct = default)
    {
        using var form = new MultipartFormDataContent();
        var streamContent = new StreamContent(fileStream);
        streamContent.Headers.ContentType = new MediaTypeHeaderValue(
            string.IsNullOrWhiteSpace(contentType) ? "video/mp4" : contentType);
        form.Add(streamContent, "file", string.IsNullOrWhiteSpace(fileName) ? "upload.mp4" : fileName);
        form.Add(new StringContent(gateCode), "gate_code");
        form.Add(new StringContent(direction.ToString()), "direction");
        form.Add(new StringContent("3.0"), "sample_fps");
        form.Add(new StringContent(enablePreprocess ? "true" : "false"), "enable_preprocess");
        form.Add(new StringContent(enableFsm ? "true" : "false"), "enable_fsm");
        form.Add(new StringContent(JsonSerializer.Serialize(activePlates)), "active_plates_json");

        using var resp = await _http.PostAsync("/api/v1/recognize-video", form, ct);
        var json = await resp.Content.ReadAsStringAsync(ct);
        if (!resp.IsSuccessStatusCode)
        {
            throw new InvalidOperationException($"Python AI Service HTTP {(int)resp.StatusCode}: {json}");
        }

        return JsonSerializer.Deserialize<AiVideoRecognizeResponse>(json)
               ?? throw new InvalidOperationException("Khong doc duoc phan hoi video JSON tu Python AI Service.");
    }

    public async Task<AiBenchmarkResponse> RunBenchmarkAsync(bool enablePreprocess, bool enableFsm, CancellationToken ct = default)
    {
        var url = $"/api/v1/benchmark?enable_preprocess={(enablePreprocess ? "true" : "false")}&enable_fsm={(enableFsm ? "true" : "false")}";
        using var req = new HttpRequestMessage(HttpMethod.Post, url);
        using var resp = await _http.SendAsync(req, ct);
        var json = await resp.Content.ReadAsStringAsync(ct);
        if (!resp.IsSuccessStatusCode)
        {
            throw new InvalidOperationException($"Python AI Service HTTP {(int)resp.StatusCode}: {json}");
        }

        return JsonSerializer.Deserialize<AiBenchmarkResponse>(json)
               ?? throw new InvalidOperationException("Khong doc duoc phan hoi benchmark tu Python AI Service.");
    }
}