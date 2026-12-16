package medibook;

import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * my-appointments.jsp - the appointments of the logged-in patient,
 * with the date, the time and the doctor added for display.
 * Calls:
 *   Patient   GET /api/patients/{id}/appointments
 *   Doctor    GET /api/slots/{slot_id}        (the date and the time)
 *   Doctor    GET /api/doctors/{doctor_id}    (the doctor's name)
 */
@WebServlet(name = "MyAppointmentsServlet", urlPatterns = {"/my-appointments"})
public class MyAppointmentsServlet extends HttpServlet 
{

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
    {
        HttpSession session = request.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) 
        {
            response.sendRedirect("login");
            return;
        }
        int patientId = ((Number) session.getAttribute("patient_id")).intValue();

        ApiClient.Reply reply = ApiClient.get(
                Config.patientUrl("/api/patients/" + patientId + "/appointments"));
        if (reply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (reply.status != 200) 
        {
            Web.showError(request, response, reply.status, Web.serviceMessage(reply.body));
            return;
        }
        JsonArray appointments;
        try 
        {
            appointments = JsonParser.parseString(reply.body).getAsJsonArray();
        } 
        catch (RuntimeException e) 
        {
            Web.showUnavailable(request, response);
            return;
        }

        // every appointment gets its slot (date + time) and its doctor
        Map<Integer, String> doctorNames = new HashMap<>();
        JsonArray enriched = new JsonArray();
        for (JsonElement element : appointments) 
        {
            JsonObject appointment = element.getAsJsonObject();
            int slotId = appointment.get("slot_id").getAsInt();
            int doctorId = appointment.get("doctor_id").getAsInt();

            ApiClient.Reply slotReply = ApiClient.get(
                    Config.doctorUrl("/api/slots/" + slotId));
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
            JsonObject slot = JsonParser.parseString(slotReply.body).getAsJsonObject();
            appointment.add("slot_date", slot.get("slot_date"));
            appointment.add("start_time", slot.get("start_time"));

            if (!doctorNames.containsKey(doctorId)) 
            {
                ApiClient.Reply doctorReply = ApiClient.get(
                        Config.doctorUrl("/api/doctors/" + doctorId));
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
                JsonObject doctor =
                        JsonParser.parseString(doctorReply.body).getAsJsonObject();
                doctorNames.put(doctorId, doctor.get("name").getAsString());
            }
            appointment.addProperty("doctor_name", doctorNames.get(doctorId));
            enriched.add(appointment);
        }

        request.setAttribute("appointments", enriched);
        request.getRequestDispatcher("/my-appointments.jsp").forward(request, response);
    }
}
