package medibook;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * slots.jsp - the free slots of one doctor, grouped by date.
 * Calls the Doctor & Schedule Service:
 *   GET /api/doctors/{id}            (for the doctor's name and fee)
 *   GET /api/doctors/{id}/slots?date= (the available slots)
 */
@WebServlet(name = "SlotServlet", urlPatterns = {"/slots"})
public class SlotServlet extends HttpServlet 
{

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
            {
        if (request.getSession(false) == null || request.getSession(false).getAttribute("patient_id") == null) 
            {
            response.sendRedirect("login");
            return;
        }

        String doctorId = request.getParameter("doctor_id");
        if (doctorId == null || !doctorId.matches("\\d+")) 
        {
            Web.showError(request, response, 400, "Please choose a doctor first");
            return;
        }

        ApiClient.Reply doctorReply = ApiClient.get(Config.doctorUrl("/api/doctors/" + doctorId));
        if (doctorReply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (doctorReply.status != 200) 
        {
            Web.showError(request, response, doctorReply.status,
                    Web.serviceMessage(doctorReply.body));
            return;
        }
        JsonObject doctor = JsonParser.parseString(doctorReply.body).getAsJsonObject();

        String date = request.getParameter("date");
        String path = "/api/doctors/" + doctorId + "/slots";
        if (date != null && !date.trim().isEmpty()) 
        {
            path = path + "?date=" + URLEncoder.encode(date.trim(), StandardCharsets.UTF_8);
        }

        ApiClient.Reply slotReply = ApiClient.get(Config.doctorUrl(path));
        if (slotReply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (slotReply.status != 200) 
        {
            Web.showError(request, response, slotReply.status,
                    Web.serviceMessage(slotReply.body));
            return;
        }
        JsonArray slots = JsonParser.parseString(slotReply.body).getAsJsonArray();

        // group the slots by date, in the order the service returned them
        Map<String, JsonArray> slotsByDate = new LinkedHashMap<>();
        for (JsonElement element : slots) 
        {
            String day = element.getAsJsonObject().get("slot_date").getAsString();
            slotsByDate.computeIfAbsent(day, key -> new JsonArray()).add(element);
        }

        request.setAttribute("doctor", doctor);
        request.setAttribute("slotsByDate", slotsByDate);
        request.setAttribute("selectedDate", date == null ? "" : date.trim());
        request.getRequestDispatcher("/slots.jsp").forward(request, response);
    }
}
